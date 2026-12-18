# Project Guidelines

Todo task manager (Spring Boot, Java 17) with a human-gated, Claude Code SDLC pipeline. This repository is Claude Code only: agents, skills and hooks live under `.claude/`.

- Read `.claude/skills/sdlc/baseline/` (starting requirements, architecture and known limitations) before changing task behavior. A story built through the pipeline has its requirements, design and plan in its run folder under `workflow-runs/`.
- Keep the demo limitations clear: there is no authentication (single-user demo), the H2 file database is for local use, and statistics are computed in memory.
- Keep the layering `TaskController` → `TaskService` → `TaskRepository`. Validate input with Bean Validation on `TaskRequest` and return errors through `GlobalExceptionHandler` in the `{status, error, message, fieldErrors[]}` shape.
- Escape user-controlled strings before inserting them into HTML in `todo-app/src/main/resources/static/`.
- Run `cd todo-app && ./mvnw --batch-mode test` after Java or UI changes (PowerShell: `.\mvnw.cmd -B test`). When API or UI behavior changes, also run the Playwright suite with `scripts/build.ps1` then `scripts/test-e2e.ps1`.
- Stories live in Jira (project KAN) and are read through the `atlassian` MCP server, never from a file in this repository or any local folder. For cross-phase work, run `/sdlc <Jira issue key>` (for example `/sdlc KAN-4`) and follow `SDLC-PIPELINE.md`. The orchestrator procedure is `.claude/agents/sdlc-orchestrator.md`; each phase is a subagent `.claude/agents/sdlc-<phase>.md`; each run saves its artifacts in `workflow-runs/<run-id>/` (formats in `.claude/skills/sdlc/artifact-templates.md`).
- For a single task-manager change outside the full cycle, use the `task-feature` skill; use the `task-reviewer` subagent for a read-only review.
- Pause for human approval at the pipeline gates; never commit, push, deploy, or open a PR without explicit approval. Once the final gate approves a story's PR, the `sdlc-pr` subagent raises it via `py -3 scripts/pr/raise_pr.py --approved` (`python3` if `py` is missing) and never with raw git or `gh` commands.
- Hooks enforce the gates: a phase subagent cannot start until the gates before it are approved, and raw `git push`, `gh pr create` and `git config` writes are blocked. Do not write a run's `state.json` or `workflow-runs/.active` yourself; the orchestrator changes them only through `.claude/hooks/sdlc_state.py`. If a hook denies a call, fix the cause rather than working around it.
- Python on Windows: use the `py -3` launcher; `python3` is usually the Microsoft Store stub.
