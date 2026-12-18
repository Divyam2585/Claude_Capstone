#!/usr/bin/env python3
"""SDLC run state: one folder per story run, workflow-runs/<run-id>/, with its artifacts and state.json.

state.json holds the story, the approval gates the user has passed, whether publishing was authorized,
and the decisions taken. workflow-runs/.active (git-ignored) names the run in progress. The orchestrator
drives this with Bash; the hook guards in .claude/hooks/ only read it. Neither file is written by hand.

    py -3 .claude/hooks/sdlc_state.py start <STORY-ID>      new run folder, becomes the active run
    py -3 .claude/hooks/sdlc_state.py resume <run-id>       make an earlier run the active one
    py -3 .claude/hooks/sdlc_state.py approve <gate>
    py -3 .claude/hooks/sdlc_state.py authorize-publish
    py -3 .claude/hooks/sdlc_state.py reset <gate>
    py -3 .claude/hooks/sdlc_state.py decide <key> "<text>"  record a decision (kept in state.json)
    py -3 .claude/hooks/sdlc_state.py show                   the active run, its folder and gates
    py -3 .claude/hooks/sdlc_state.py list                   every run folder
    py -3 .claude/hooks/sdlc_state.py clear                  stop the active run (the folder is kept)

Gates, in order: requirements, architecture, design-review, plan, review, final.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sdlc_secrets  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GATES = ("requirements", "architecture", "design-review", "plan", "review", "final")
STORY_ID = re.compile(r"^[A-Za-z][A-Za-z0-9]*-\d+$")
RUN_ID = re.compile(r"^[A-Za-z0-9_-]+$")
DECISION_KEY = re.compile(r"^[a-z0-9_-]{1,40}$")
MAX_DECISION_CHARS = 2000


class StateError(Exception):
    pass


def runs_dir(root: Path = ROOT) -> Path:
    return Path(root) / "workflow-runs"


def active_path(root: Path = ROOT) -> Path:
    return runs_dir(root) / ".active"


def run_dir(run_id: str, root: Path = ROOT) -> Path:
    return runs_dir(root) / run_id


def state_path(run_id: str, root: Path = ROOT) -> Path:
    return run_dir(run_id, root) / "state.json"


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".sdlc-state-", suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)
    os.replace(temp, path)


def active_run_id(root: Path = ROOT) -> str | None:
    path = active_path(root)
    if not path.is_file():
        return None
    run_id = path.read_text(encoding="utf-8").strip()
    if not RUN_ID.match(run_id):
        raise StateError(f"{path} does not hold a valid run id; run `clear`")
    return run_id


def _read(run_id: str, root: Path) -> dict:
    path = state_path(run_id, root)
    if not path.is_file():
        raise StateError(f"Run '{run_id}' has no state.json at {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise StateError(f"{path} is unreadable ({error})") from error
    if not isinstance(data, dict) or not isinstance(data.get("approvals"), dict) or not data.get("story_id"):
        raise StateError(f"{path} has an unexpected shape")
    data.setdefault("decisions", {})
    return data


def load(root: Path = ROOT) -> dict | None:
    """The active run's state (including its run_id), or None when no run is active."""
    run_id = active_run_id(root)
    if run_id is None:
        return None
    state = _read(run_id, root)
    state["run_id"] = run_id
    return state


def save(state: dict, root: Path = ROOT) -> None:
    run_id = state["run_id"]
    body = {k: v for k, v in state.items() if k != "run_id"}
    body = {"run_id": run_id, **body}
    _write_atomic(state_path(run_id, root), json.dumps(body, indent=2) + "\n")


def is_approved(state: dict, gate: str) -> bool:
    return state.get("approvals", {}).get(gate) is True


def missing_gates(state: dict, needs: str) -> list[str]:
    """Gates that must be approved before a phase that needs `needs`, and are not yet."""
    return [g for g in GATES[: GATES.index(needs) + 1] if not is_approved(state, g)]


def start(story_id: str, root: Path = ROOT, now: datetime | None = None) -> tuple[dict, bool]:
    if not STORY_ID.match(story_id or ""):
        raise StateError(f"'{story_id}' is not a story ID like US-108")
    story_id = story_id.upper()
    existing = load(root)
    if existing:
        if existing["story_id"] == story_id:
            return existing, True
        raise StateError(
            f"A run for {existing['story_id']} is active ({existing['run_id']}). Ask the user whether to "
            f"abandon it, then run `clear` before starting {story_id}."
        )
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    run_id = f"{stamp}-{story_id.lower()}"
    folder = run_dir(run_id, root)
    if folder.exists():
        raise StateError(f"{folder} already exists; try again in a second")
    state = {
        "run_id": run_id,
        "story_id": story_id,
        "approvals": {g: False for g in GATES},
        "publish_authorized": False,
        "decisions": {},
    }
    folder.mkdir(parents=True)
    save(state, root)
    _write_atomic(active_path(root), run_id + "\n")
    return state, False


def resume(run_id: str, root: Path = ROOT) -> dict:
    if not RUN_ID.match(run_id or ""):
        raise StateError(f"'{run_id}' is not a run id")
    current = active_run_id(root)
    if current and current != run_id:
        raise StateError(f"Run {current} is active. Ask the user whether to abandon it, then run `clear`.")
    state = _read(run_id, root)
    state["run_id"] = run_id
    _write_atomic(active_path(root), run_id + "\n")
    return state


def _require(root: Path) -> dict:
    state = load(root)
    if state is None:
        raise StateError("No active run. Start one with: start <STORY-ID>")
    return state


def approve(gate: str, root: Path = ROOT) -> dict:
    if gate not in GATES:
        raise StateError(f"Unknown gate '{gate}'. Gates: {', '.join(GATES)}")
    state = _require(root)
    earlier = [g for g in GATES[: GATES.index(gate)] if not is_approved(state, g)]
    if earlier:
        raise StateError(f"Cannot approve '{gate}' before: {', '.join(earlier)}")
    state["approvals"][gate] = True
    save(state, root)
    return state


def authorize_publish(root: Path = ROOT) -> dict:
    state = _require(root)
    if not is_approved(state, "final"):
        raise StateError("Cannot authorize publishing before the 'final' gate is approved")
    state["publish_authorized"] = True
    save(state, root)
    return state


def reset(gate: str, root: Path = ROOT) -> dict:
    if gate not in GATES:
        raise StateError(f"Unknown gate '{gate}'. Gates: {', '.join(GATES)}")
    state = _require(root)
    for later in GATES[GATES.index(gate):]:
        state["approvals"][later] = False
    state["publish_authorized"] = False
    save(state, root)
    return state


def decide(key: str, text: str, root: Path = ROOT) -> dict:
    if not DECISION_KEY.match(key or ""):
        raise StateError("A decision key is 1 to 40 lowercase letters, digits, '-' or '_'")
    text = (text or "").strip()
    if not text or len(text) > MAX_DECISION_CHARS:
        raise StateError(f"A decision is 1 to {MAX_DECISION_CHARS} characters")
    if sdlc_secrets.find_secret(text):
        raise StateError("That text looks like a secret or credential. Use <redacted> instead.")
    state = _require(root)
    state["decisions"][key] = text
    save(state, root)
    return state


def clear(root: Path = ROOT) -> bool:
    """Stop the active run. The run folder, with its artifacts and state, is kept as evidence."""
    path = active_path(root)
    if path.is_file():
        path.unlink()
        return True
    return False


def list_runs(root: Path = ROOT) -> list[dict]:
    found = []
    base = runs_dir(root)
    if not base.is_dir():
        return found
    active = active_run_id(root)
    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        try:
            state = _read(folder.name, root)
        except StateError:
            continue
        done = [g for g in GATES if is_approved(state, g)]
        found.append({"run_id": folder.name, "story_id": state["story_id"], "approved": len(done), "active": folder.name == active})
    return found


def summary(state: dict) -> str:
    """One line for the session-start context."""
    open_gates = [g for g in GATES if not is_approved(state, g)]
    where = f"open gates: {', '.join(open_gates)}" if open_gates else "all gates approved"
    return f"{state['story_id']} (run {state['run_id']}), {where}"


def describe(state: dict) -> str:
    lines = [f"Story: {state['story_id']}", f"Run:   {state['run_id']}", f"Folder: workflow-runs/{state['run_id']}/"]
    lines += [f"  {'approved' if is_approved(state, g) else 'open    '}  {g}" for g in GATES]
    lines.append(f"  publish authorized: {'yes' if state.get('publish_authorized') is True else 'no'}")
    if state.get("decisions"):
        lines.append(f"  decisions recorded: {', '.join(state['decisions'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    usage = (
        "usage: sdlc_state.py start <STORY-ID> | resume <run-id> | approve <gate> | authorize-publish | "
        "reset <gate> | decide <key> <text> | show | list | clear"
    )
    if not args:
        print(usage, file=sys.stderr)
        return 1
    command, rest = args[0], args[1:]
    try:
        if command == "start" and len(rest) == 1:
            state, resumed = start(rest[0], root)
            print(("Resuming the active run.\n" if resumed else "Run started.\n") + describe(state))
        elif command == "resume" and len(rest) == 1:
            print("Run resumed.\n" + describe(resume(rest[0], root)))
        elif command == "approve" and len(rest) == 1:
            print(describe(approve(rest[0], root)))
        elif command == "authorize-publish" and not rest:
            print(describe(authorize_publish(root)))
        elif command == "reset" and len(rest) == 1:
            print(describe(reset(rest[0], root)))
        elif command == "decide" and len(rest) >= 2:
            print(describe(decide(rest[0], " ".join(rest[1:]), root)))
        elif command == "show" and not rest:
            state = load(root)
            print(describe(state) if state else "No active run.")
        elif command == "list" and not rest:
            runs = list_runs(root)
            if not runs:
                print("No runs yet.")
            for run in runs:
                print(f"{'*' if run['active'] else ' '} {run['run_id']}  {run['story_id']}  {run['approved']}/{len(GATES)} gates approved")
        elif command == "clear" and not rest:
            print("Active run stopped; its folder is kept." if clear(root) else "No active run.")
        else:
            print(usage, file=sys.stderr)
            return 1
    except StateError as error:
        print(f"sdlc_state: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
