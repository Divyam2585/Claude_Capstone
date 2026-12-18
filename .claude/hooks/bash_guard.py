#!/usr/bin/env python3
"""PreToolUse guard for shell commands (matcher: Bash|PowerShell). Fails closed.

Registered once in .claude/settings.json (no role: every call, including subagents) and again in the
frontmatter of each subagent that has a shell, with --role, so that agent gets tighter limits:

  (none)     main session / orchestrator
  review     sdlc-code-review: a single read-only git command
  verify     sdlc-verification: run checks only; no file, Git-state or dependency changes
  nopublish  sdlc-implementation: no commits, no publishing
  publish    sdlc-pr: may run scripts/pr/raise_pr.py once the final gate allows it; no raw commits

Rules for every role:
  * git push, git remote changes and gh (except read-only gh) are blocked. Publishing goes only through
    scripts/pr/raise_pr.py, and only while the run state shows the final gate approved AND publishing
    authorized for the same story, with no --branch/--base override and no chaining.
  * Git config writes and .env* files are blocked.
  * A run's state.json and workflow-runs/.active are read only through sdlc_state.py show, and
    sdlc_state.py runs only from the main session (the orchestrator).

Claude Code treats exit code 2 from a PreToolUse hook as "block this call and show stderr to Claude".
These are guardrails against mistakes, not a security boundary.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sdlc_state  # noqa: E402

# "git" followed by optional global options (-c k=v, -C dir, --flag) and a space.
GIT = r"(?i)\bgit(?:\s+(?:-[cC]\s+\S+|--[\w-]+(?:=\S+)?))*\s+"

IS_PUSH = re.compile(GIT + r"push\b")
IS_REMOTE_CHANGE = re.compile(GIT + r"remote\s+(?:add|set-url|set-head|rename|remove|rm|prune|update)\b")
IS_GH = re.compile(r"(?i)(?:^|[;&|(\s])gh(?:\.exe)?(?:\s|$)")
GH_READ_ONLY = re.compile(
    r"(?i)^\s*gh(?:\.exe)?\s+(?:--version|auth\s+status|pr\s+(?:view|list|status|checks)\b[^;&|`$<>]*)\s*$"
)
# Looking gh up (which gh, where gh, Get-Command gh) is not running it.
GH_LOOKUP = re.compile(r"(?i)\b(?:which|where(?:\.exe)?|type|command\s+-v|Get-Command(?:\s+-Name)?)\s+gh(?:\.exe)?(?=\s|$|[;&|)])")
IS_COMMIT = re.compile(GIT + r"commit\b")
GIT_CONFIG = re.compile(GIT + r"config\b(?P<args>[^;&|)]*)")
ENV_FILE = re.compile(r"(?i)(?:^|[\s/\\\"'=<])\.env(?:\.[\w.-]+)?(?=$|[\s\"';|&>])")

# The lookbehind keeps the ".py" at the end of a file name (cp a.py b.py) from reading as the py launcher.
_INTERPRETER = r"(?<![\w.-])(?:py(?:\s+-\d(?:\.\d+)?)?|python3?(?:\.exe)?)"
RUNS_RAISE_PR = re.compile(r"(?i)\b" + _INTERPRETER + r"\s+(?:-\S+\s+)*(?:\S*[/\\])?raise_pr\.py\b")
RAISE_PR_STRICT = re.compile(
    r"(?i)^\s*" + _INTERPRETER + r"\s+(?:\.[/\\])?scripts[/\\]pr[/\\]raise_pr\.py(?=\s|$)"
)
RUNS_STATE_CLI = re.compile(r"(?i)\b" + _INTERPRETER + r"\s+(?:-\S+\s+)*(?:\S*[/\\])?sdlc_state\.py\b")
STATE_CLI_STRICT = re.compile(
    r"(?i)^\s*" + _INTERPRETER + r"\s+(?:\.[/\\])?\.claude[/\\]hooks[/\\]sdlc_state\.py\s+"
    r"(?:start|resume|approve|authorize-publish|reset|decide|show|list|clear)\b"
)
# workflow-runs/.active and workflow-runs/<run-id>/state.json
STATE_FILE = re.compile(r"(?i)workflow-runs[/\\](?:\.active\b|[^\s\"']*state\.json)")

REVIEW_ALLOWED = re.compile(
    r"(?i)^\s*git(?:\s+--no-pager)?\s+(?:status|diff|log|show|ls-files|rev-parse|blame|diff-tree|cat-file|describe|"
    r"shortlog|branch\s+(?:--show-current|--list|-v|-vv|-a))(?:\s|$)"
)

LOCAL_URL = re.compile(r"(?i)^https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)")
DOWNLOAD = re.compile(r"(?i)(?:^|[;&|(\s])(?:curl|wget|iwr|irm)(?:\.exe)?(?:\s|$)|Invoke-(?:WebRequest|RestMethod)")
NESTED_SHELL = re.compile(r"(?i)(?:^|[;&|(\s])(?:powershell|pwsh|cmd)(?:\.exe)?(?:\s|$)")
PROJECT_RUN = re.compile(r"(?i)scripts[/\\](?:build|run|test-e2e)\.ps1|\bmvnw(?:\.cmd)?\b")

VERIFY_MUTATING = [
    ("file delete/move/copy/create",
     r"(?i)(?:^|[;&|(\s])(?:rm|rmdir|del|erase|mv|move|cp|copy|touch|mkdir|ln|tee|truncate|chmod|chown|dd)(?:\.exe)?(?:\s|$)"),
    ("in-place edit", r"(?i)\bsed\s+(?:-\w*i|--in-place)"),
    ("Git state change",
     GIT + r"(?:add|commit|checkout|switch|reset|restore|clean|stash|merge|rebase|cherry-pick|revert|apply|am|mv|rm|"
     r"tag|init|clone|pull|fetch|worktree|submodule|gc|prune|branch\s+-[dDmMcC])\b"),
    ("dependency install",
     r"(?i)\b(?:npm|yarn|pnpm|bun)\s+(?:install|i|add|ci|update|upgrade|uninstall|remove|link)\b"
     r"|\bpip3?\s+(?:install|uninstall)\b|\b(?:winget|choco|scoop|apt|apt-get|brew)\s"),
    ("file cmdlet",
     r"(?i)\b(?:Set|Add|Clear)-Content\b|\b(?:Out-File|Remove-Item|Move-Item|Copy-Item|New-Item|Rename-Item)\b"),
]


def has_unquoted_operator(text: str) -> bool:
    """True if text has a shell operator (; & | < > or a newline) outside single or double quotes."""
    quote = ""
    for ch in text:
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch in ";&|<>\n\r":
            return True
    return False


def check_raise_pr(cmd: str, role: str, root: Path) -> str | None:
    if role in ("review", "verify", "nopublish"):
        return f"Blocked for this agent ({role}): only the PR phase runs scripts/pr/raise_pr.py."
    match = RAISE_PR_STRICT.match(cmd)
    if not match:
        return "Run it exactly as: py -3 scripts/pr/raise_pr.py --story <ID> --title \"...\" --body-file target/pr-body.md ..."
    if "$(" in cmd or "`" in cmd or has_unquoted_operator(cmd):
        return "Blocked: run raise_pr.py on its own, with no chaining, pipes, redirects or substitutions."
    try:
        tokens = shlex.split(cmd[match.end():], posix=True)
    except ValueError:
        return "Blocked: could not parse the raise_pr.py arguments (unbalanced quotes)."
    flags = {t.split("=", 1)[0] for t in tokens if t.startswith("--")}
    if flags & {"--branch", "--base"}:
        return "Blocked: do not override --branch or --base; the script derives them from the story."
    if "--dry-run" in flags:
        return None  # changes nothing
    if not (Path(root) / ".claude" / "publish.json").is_file():
        return "Blocked: publishing is not configured (.claude/publish.json is missing)."
    if "--approved" not in flags:
        return "Blocked: use --dry-run to preview, or --approved once the user authorized the PR at the final gate."
    state = sdlc_state.load(root)
    if state is None:
        return "Blocked: no active SDLC run, so publishing was not authorized."
    if not sdlc_state.is_approved(state, "final") or state.get("publish_authorized") is not True:
        return (
            "Blocked: the user has not authorized raising the PR (final gate approved and publishing "
            "authorized). Ask at the final gate; do not set it yourself."
        )
    story = None
    for index, token in enumerate(tokens):
        if token == "--story" and index + 1 < len(tokens):
            story = tokens[index + 1]
        elif token.startswith("--story="):
            story = token.split("=", 1)[1]
    if (story or "").upper() != state["story_id"]:
        return f"Blocked: --story must be {state['story_id']}, the story the user authorized."
    return None


def check_git_config(cmd: str) -> str | None:
    for match in GIT_CONFIG.finditer(cmd):  # every `git config`, not just the first
        args = re.sub(r"\d*[<>]+\s*&?\S*", " ", match.group("args"))  # drop redirects such as >/dev/null, 2>&1
        tokens = [t for t in re.split(r"\s+", args) if t]
        write_flag = any(
            re.match(r"^(--(global|system|local|worktree|file|add|unset|unset-all|replace-all|edit|rename-section|remove-section)|-e|-f)$", t)
            for t in tokens
        )
        positional = sum(1 for t in tokens if not t.startswith("-"))
        if write_flag or positional >= 2:
            return "Blocked: Git config must not be changed. Reading values (git config user.name) is allowed."
    return None


def check_verify(cmd: str) -> str | None:
    cleaned = re.sub(r"2>&1|&>\s*/dev/null|2?>\s*/dev/null|2?>\s*NUL\b", "", cmd)
    if ">" in cleaned:
        return "Blocked for verification: output redirection to files is not allowed."
    for name, pattern in VERIFY_MUTATING:
        if re.search(pattern, cmd):
            return f"Blocked for verification (read-only role): {name}. Run checks only; do not modify files, Git state, or dependencies."
    local_call = False
    if DOWNLOAD.search(cmd):
        urls = re.findall(r"(?i)https?://[^\s\"'<>]+", cmd)
        if not urls or not all(LOCAL_URL.match(u) for u in urls):
            return "Blocked for verification: downloads are not allowed. Calling the app on localhost is."
        local_call = True
    if NESTED_SHELL.search(cmd) and not (PROJECT_RUN.search(cmd) or local_call):
        return "Blocked for verification: a nested shell is allowed only to run the project scripts (scripts/build.ps1, run.ps1, test-e2e.ps1), mvnw, or a call to the app on localhost."
    return None


def evaluate(cmd: str, role: str = "", root: Path = ROOT) -> str | None:
    """A reason to block the command, or None to allow it."""
    if ENV_FILE.search(cmd):
        return "Blocked: .env* files may contain secrets and must not be accessed."
    reason = check_git_config(cmd)
    if reason:
        return reason

    # Run state: read it with sdlc_state.py show; only the orchestrator (main session) changes it.
    if STATE_FILE.search(cmd):
        return "Blocked: do not read or write a run's state.json or workflow-runs/.active directly; use .claude/hooks/sdlc_state.py show."
    if RUNS_STATE_CLI.search(cmd):
        if role:
            return f"Blocked for this agent ({role}): only the orchestrator changes the run state."
        if not STATE_CLI_STRICT.match(cmd) or "$(" in cmd or "`" in cmd or has_unquoted_operator(cmd):
            return "Run it exactly as: py -3 .claude/hooks/sdlc_state.py <start|resume|approve|authorize-publish|reset|decide|show|list|clear> [args], on its own."

    # Publishing.
    if IS_PUSH.search(cmd) or IS_REMOTE_CHANGE.search(cmd):
        return "Blocked: raw git push and git remote changes are not allowed. Publishing goes only through scripts/pr/raise_pr.py after the final gate."
    if IS_GH.search(GH_LOOKUP.sub("", cmd)) and not GH_READ_ONLY.match(cmd):
        return "Blocked: gh is limited to 'gh auth status' and 'gh pr view|list|status|checks'. Pull requests are opened only by scripts/pr/raise_pr.py."
    if RUNS_RAISE_PR.search(cmd):
        reason = check_raise_pr(cmd, role, root)
        if reason:
            return reason

    if role in ("nopublish", "publish") and IS_COMMIT.search(cmd):
        return "Blocked for this agent: do not run git commit. Commits are made only by scripts/pr/raise_pr.py."
    if role == "review":
        if re.search(r"[;&|<>`]|\$\(|--output", cmd):
            return "Blocked for code review: use a single read-only git command without pipes, redirects, or chaining. Use Read and Grep for files."
        if not REVIEW_ALLOWED.match(cmd):
            return "Blocked for code review: only read-only git inspection (status, diff, log, show, ls-files, rev-parse, blame) is allowed."
    if role == "verify":
        return check_verify(cmd)
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", default="", choices=["", "review", "verify", "nopublish", "publish"])
    try:
        args = parser.parse_args()
        payload = json.load(sys.stdin)
        if payload.get("tool_name") not in ("Bash", "PowerShell"):
            return 0
        reason = evaluate(str((payload.get("tool_input") or {}).get("command") or ""), args.role)
    except SystemExit:
        print("bash_guard: bad arguments (failing closed)", file=sys.stderr)
        return 2
    except Exception as error:  # fail closed
        print(f"bash_guard error (failing closed): {error}", file=sys.stderr)
        return 2
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
