#!/usr/bin/env python3
"""Run Maven tests once for each distinct pending Java/app source snapshot."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
APP_DIR = ROOT / "todo-app"
SOURCE_PREFIXES = (
    "todo-app/src/main/java/",
    "todo-app/src/main/resources/",
    "todo-app/src/test/java/",
    "todo-app/src/test/resources/",
)
SOURCE_FILES = {"todo-app/pom.xml"}
TAIL_LINES = 40


def maven_command() -> list[str]:
    """Maven wrapper from todo-app/ when present, otherwise a system mvn."""
    if os.name == "nt":
        wrapper = APP_DIR / "mvnw.cmd"
        if wrapper.is_file():
            return [str(wrapper)]
    else:
        wrapper = APP_DIR / "mvnw"
        if wrapper.is_file():
            return ["sh", str(wrapper)]
    return ["mvn"]


def changed_paths() -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail or f"git status exited with status {result.returncode}")

    paths: list[str] = []
    for record in result.stdout.split(b"\0"):
        if not record:
            continue
        if len(record) < 4:
            raise RuntimeError("Could not parse git status output.")
        path = os.fsdecode(record[3:])
        if path in SOURCE_FILES or path.startswith(SOURCE_PREFIXES):
            paths.append(path)
    return sorted(set(paths))


def source_fingerprint(paths: list[str]) -> str:
    digest = hashlib.sha256()
    for relative_path in paths:
        digest.update(relative_path.encode("utf-8", errors="surrogateescape"))
        digest.update(b"\0")
        path = ROOT / relative_path
        if path.is_file():
            digest.update(path.read_bytes())
        else:
            digest.update(b"<deleted>")
        digest.update(b"\0")
    return digest.hexdigest()


def state_file() -> Path:
    root_hash = hashlib.sha256(str(ROOT).encode()).hexdigest()[:16]
    directory = Path(tempfile.gettempdir()) / "claude-sdlc-hooks"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{root_hash}-post-tool-use.sha256"


def main() -> int:
    try:
        paths = changed_paths()
        if not paths:
            return 0
        fingerprint = source_fingerprint(paths)
        marker = state_file()
        if marker.is_file() and marker.read_text(encoding="ascii").strip() == fingerprint:
            return 0
        marker.write_text(fingerprint + "\n", encoding="ascii")
    except (OSError, RuntimeError) as error:
        print(f"PostToolUse test hook could not inspect source changes: {error}", file=sys.stderr)
        return 1

    print("PostToolUse: Java/app source changed; running `mvnw --batch-mode test` in todo-app/.")
    try:
        result = subprocess.run(
            [*maven_command(), "--batch-mode", "test"],
            cwd=APP_DIR,
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        print(f"PostToolUse: could not start Maven: {error}", file=sys.stderr)
        return 1
    if result.returncode == 0:
        return 0
    # Claude Code only shows a PostToolUse hook's stderr to Claude on exit code 2
    # (any other non-zero code is a non-blocking error the user sees but Claude does not).
    output = (result.stdout + result.stderr).strip().splitlines()
    print(
        f"PostToolUse: Maven tests failed with exit status {result.returncode}. "
        "Fix the failures before continuing. Last lines of output:\n" + "\n".join(output[-TAIL_LINES:]),
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
