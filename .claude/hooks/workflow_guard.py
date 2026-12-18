#!/usr/bin/env python3
"""PreToolUse guard for the SDLC pipeline (matcher: Agent|Task|Write|Edit|MultiEdit).

1. Agent: a phase subagent starts only while a run is active, every earlier stage has saved its
   artifact in workflow-runs/<run-id>/, and every approval gate after those stages is approved.
2. Write/Edit: the run state (state.json, .active) is never written directly, and secret-like text is
   kept out of the run artifacts, CHANGELOG.md and the PR body.

Claude Code treats exit code 2 from a PreToolUse hook as "block this call and show stderr to Claude".
Any unexpected error also blocks (fail closed), so a bug here is loud rather than silently permissive.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sdlc_secrets  # noqa: E402
import sdlc_state  # noqa: E402

# (phase subagent, artifact it leaves in the run folder, approval gate that follows it)
STAGES = (
    ("sdlc-requirements", "01-requirements.md", "requirements"),
    ("sdlc-architecture", "02-architecture.md", "architecture"),
    ("sdlc-design-review", "03-design-review.md", "design-review"),
    ("sdlc-planning", "04-plan.md", "plan"),
    ("sdlc-implementation", "05-implementation.md", None),
    ("sdlc-code-review", "06-code-review.md", "review"),
    ("sdlc-verification", "07-verification.md", "final"),
    ("sdlc-pr", "08-pr.md", None),
)

SCANNED_FILES = {"changelog.md", "target/pr-body.md"}


def relative_path(file_path: str, root: Path) -> str | None:
    """Path relative to the project root, lower-cased with forward slashes; None if outside it."""
    path = Path(file_path)
    if not path.is_absolute():
        path = root / path
    try:
        return path.resolve().relative_to(root.resolve()).as_posix().lower()
    except ValueError:
        return None


def written_text(tool_input: dict) -> str:
    parts = [str(tool_input.get("content") or ""), str(tool_input.get("new_string") or "")]
    for edit in tool_input.get("edits") or []:
        if isinstance(edit, dict):
            parts.append(str(edit.get("new_string") or ""))
    return "\n".join(parts)


def check_agent(subagent: str, root: Path) -> str | None:
    if subagent == "sdlc-orchestrator":
        return (
            "The orchestrator must run in the main session (/sdlc), not as a subagent: "
            "subagents cannot launch the phase subagents or ask the user the approval questions."
        )
    names = [stage[0] for stage in STAGES]
    if subagent not in names:
        return None  # not an SDLC phase agent
    state = sdlc_state.load(root)
    if state is None:
        return (
            f"No active SDLC run, so '{subagent}' cannot start. Run /sdlc <story>, which starts a run "
            "with: py -3 .claude/hooks/sdlc_state.py start <STORY-ID>"
        )
    folder = sdlc_state.run_dir(state["run_id"], root)
    for earlier, artifact, gate in STAGES[: names.index(subagent)]:
        saved = folder / artifact
        if not saved.is_file() or saved.stat().st_size == 0:
            return (
                f"Stage order violation: '{subagent}' cannot run before '{earlier}' has saved "
                f"workflow-runs/{state['run_id']}/{artifact}. Run the earlier stage first; never create the file to get past this."
            )
        if gate and not sdlc_state.is_approved(state, gate):
            return (
                f"Approval required: gate '{gate}' is not approved by the user for {state['story_id']}, "
                f"so '{subagent}' cannot start. Ask the user at that gate; do not set it yourself."
            )
    return None


def check_write(tool_input: dict, root: Path) -> str | None:
    file_path = tool_input.get("file_path")
    if not file_path:
        return None
    rel = relative_path(str(file_path), root)
    if rel is None:
        return None
    if rel == "workflow-runs/.active" or (rel.startswith("workflow-runs/") and rel.endswith("/state.json")):
        return "The run state is changed only through .claude/hooks/sdlc_state.py, never by editing its files."
    if not (rel.startswith("workflow-runs/") or rel in SCANNED_FILES):
        return None
    pattern = sdlc_secrets.find_secret(written_text(tool_input))
    if pattern:
        return (
            f"Blocked: text written to '{rel}' looks like a secret or credential "
            f"(pattern: {pattern.pattern[:40]}...). Replace it with <redacted> and retry."
        )
    return None


def evaluate(payload: dict, root: Path = ROOT) -> str | None:
    """A reason to block the call, or None to allow it."""
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input") or {}
    if tool in ("Agent", "Task"):
        return check_agent(str(tool_input.get("subagent_type") or ""), root)
    if tool in ("Write", "Edit", "MultiEdit"):
        return check_write(tool_input, root)
    return None


def main() -> int:
    try:
        reason = evaluate(json.load(sys.stdin))
    except Exception as error:  # fail closed
        print(f"workflow_guard error (failing closed): {error}", file=sys.stderr)
        return 2
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
