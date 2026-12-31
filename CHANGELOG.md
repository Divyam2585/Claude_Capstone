# Changelog

## Start the orchestrator directly and make the skills generic

- Remove the `/sdlc` launcher skill. The orchestrator is started directly with `claude --agent sdlc-orchestrator "<Jira issue key>"`.
- Split the shared references into two generic skills, `.claude/skills/artifact-templates/` and `.claude/skills/pr-template/`, and update every path to them.
- Add two shared skills, `agent-boundaries` (all eight phase agents) and `project-conventions` (the six agents that design, build, review or verify), listed under `skills:` in each agent. The repeated boundary sentence in four agents now points to the skill.
- PRs are now titled `[AI-Generated] <PR title>` so reviewers can see at once that they were generated.
- Set a model per phase agent (the reason is a comment beside `model:` in each file): opus for architecture, design review and code review; sonnet for the orchestrator, requirements, planning and implementation; haiku for verification and the PR phase.

## Slim the hooks to two PowerShell guards and keep Jira in step with the run

- The orchestrator now moves the Jira issue to In Progress when it picks the story up. After the PR is raised it comments the phases done, the artifacts, the review and verification results, the accepted limitations and the PR link, and moves the issue to Done. With no PR it comments and leaves the issue In Progress. It gained `transitionJiraIssue` and `addOrEditJiraIssueComment`; a failed Jira write never blocks the pipeline.

- Replace the Python hooks and helpers with two PowerShell guards, `.claude/hooks/workflow-guard.ps1` (phase order, approval gates, secrets in artifacts) and `.claude/hooks/bash-guard.ps1` (publishing, Git config, `.env`, and the `review`, `verify` and `nopublish` roles in four subagents), registered as the only two `PreToolUse` hooks in `.claude/settings.json`. This follows the layout of the `AutomatedDocumentationSync` reference repository and removes the Python dependency from the pipeline.
- Remove the SessionStart hook, the PostToolUse hook that ran Maven after every edit, `sdlc_state.py`, `sdlc_secrets.py`, `test_guards.py` and `scripts/pr/raise_pr.py` with its tests.
- The orchestrator now writes `state.json` itself and publishes: `sdlc-pr` prepares `target/pr-body.md`, `08-pr.md`, the branch `story/<id>-<slug>` and two local commits, then the orchestrator runs `git push -u origin <branch>` and `gh pr create --label ai-generated`, which the guard allows only after the final gate. `sdlc-pr` can no longer push.
- Remove the read-only baseline snapshot (`.claude/skills/sdlc/baseline/`) and the `task-feature` skill. The phase agents read `README.md` and the code in `todo-app/` instead.

## Add GET /api/tasks/recent for recently updated tasks (US-108, Jira KAN-4)

- Add `GET /api/tasks/recent`, which returns the most recently updated tasks first (equal `updatedAt`: higher id first, tasks without `updatedAt` last, completed tasks included). The optional `limit` is 1 to 50 and defaults to 5. Any other `limit` that reaches the app returns 400 in the existing error shape with the message `limit must be a whole number from 1 to 50.`. A malformed percent-escape such as `limit=%ZZ` is rejected by Tomcat with 400 in Spring Boot's default error body instead.
- Add `InvalidLimitException` with a handler in `GlobalExceptionHandler`, `TaskRepository.findAllBy(Pageable)`, `TaskService.recent` with a strict ASCII-digit parse, and the `GET /recent` route in `TaskController`. The change only adds code: existing endpoints, the UI, the schema and the dependencies are unchanged.
- Add `RecentTasksServiceTest` (30 tests) and `RecentTasksApiTest` (36 tests); the JUnit total goes from 13 to 79.
- Document the endpoint in `README.md`, with an example response and the new test count.

## Read stories from Jira only

- `/sdlc` now takes a Jira issue key (for example `/sdlc KAN-4`). The orchestrator reads the issue through the `atlassian` MCP server (read-only), records the Jira key and URL as the story source, and stops with a clear message if Jira is not signed in or the issue cannot be read. It no longer accepts a file path or pasted story text.
- Remove the `stories/` folder and `scripts/story/read_story.py`. The story format moved to "Provide the story from Jira" in `SDLC-PIPELINE.md`, and US-108 now lives in Jira as KAN-4.
- Rewrite `mcp.md` for the OAuth setup in `.mcp.json` and make the MCP connection a prerequisite in `README.md`. Update `CLAUDE.md`, the `/sdlc` skill, the requirements artifact template and the session-start hook message.

## Make the SDLC pipeline Claude Code only

- Remove the `.github/` folder (Copilot agents, prompts, skills and hooks, PR template, CI workflow). Everything the pipeline needs now lives under `.claude/` or in `CLAUDE.md`.
- Add `.claude/agents/sdlc-orchestrator.md`, which holds the orchestration procedure; `/sdlc` now loads it, and `claude --agent sdlc-orchestrator` runs the same procedure.
- Make each `sdlc-*` phase subagent self-contained by folding in the steps that used to live in `.github/skills/` and `.github/prompts/`.
- Add the `task-reviewer` subagent and the `task-feature` skill (ported from the Copilot versions), and `CLAUDE.md` (from `copilot-instructions.md`).
- Move the PR template to `.claude/skills/sdlc/pr-template.md` and drop its "CI result" line.
- Register the lifecycle hooks in `.claude/settings.json`, where Claude Code reads them. The test hook now exits with code 2 on a Maven failure so Claude sees the failure.
- Move each story's pipeline output from four cumulative root documents (`requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md`) into one folder per run, `workflow-runs/<run-id>/`, with artifacts `01` to `08` and a `state.json` (story, approvals, decisions). Review and verification results are now kept, and the folder is committed with the PR as evidence. The app's starting requirements, architecture and known limitations moved to `.claude/skills/sdlc/baseline/`, and the in-progress US-108 sections moved unchanged into its run folder.
- Make the read-only phase subagents (requirements, architecture, design review, planning, code review, verification) return their artifact as text for the orchestrator to save; add `.claude/skills/sdlc/artifact-templates.md` with the formats and a conciseness rule.
- Add gate enforcement: `.claude/hooks/sdlc_state.py` records approvals and decisions in the run's `state.json` (with a git-ignored `workflow-runs/.active` pointing at the run in progress); `.claude/hooks/workflow_guard.py` blocks a phase until the earlier artifacts are saved and gates approved, and blocks secrets in run artifacts; `.claude/hooks/bash_guard.py` blocks raw `git push`, `gh pr create` and `git config` writes, gates `raise_pr.py` on the final approval, and gives the review, verification, implementation and PR subagents role-limited shells. Tests: `.claude/hooks/test_guards.py`.
- Match the layout of the reference orchestration repo: the hook scripts and run-state helper live in `.claude/hooks/` (moved from `scripts/hooks/` and `scripts/sdlc/`); `.claude/publish.json` pins the repository and base branch PRs go to, and `scripts/pr/raise_pr.py` now refuses to run unless it exists and `origin` is that repository; `.claude/settings.json` denies reading `.env` files; `sdlc-pr` checks `gh auth status` before publishing.
- Fix guard false positives: a `.py` file name no longer reads as the Python launcher, `$(git config user.name)` no longer reads as a config write, and looking up `gh` is not running it.
- Remove the `docs/` folder (analysis, plan, design, review, test results, deployment notes and the CodeMie assistant-workflow documents). The pipeline's baseline moved to `.claude/skills/sdlc/baseline/` and the PR template to `.claude/skills/sdlc/pr-template.md`. The removed files remain in the initial commit `ea4c2ed`.
- Remove the GitHub Actions CI workflow. `scripts/pr/raise_pr.py` still runs `mvnw verify` before it opens a PR.

## SDLC pipeline for the Todo task manager

- Add an eight-phase SDLC pipeline: Claude Code subagents under `.claude/agents/` driven by the `/sdlc` command in `.claude/skills/sdlc/`, and matching Copilot agents, prompts and skills under `.github/`.
- Add `scripts/pr/raise_pr.py`, which verifies with the Maven wrapper in `todo-app/`, scans for secrets, and commits, pushes and opens a pull request labelled `ai-generated`, only after the final approval gate.
- Add `scripts/story/read_story.py` so a story can be read from a `.txt`, `.md` or `.docx` file in `stories/`.
- Add Copilot lifecycle hooks, a PR template, and GitHub Actions CI that runs `mvnw verify` on Java 17.
- Add baseline `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` describing the existing task manager.

## Task management enhancements

- Validate task input and return structured errors; add priority, due date with an overdue flag, filtering and search, statistics, created and updated timestamps, and a web UI.
- Add JUnit tests, Gherkin features and a Playwright suite. See `docs/01-analysis/jira-backlog.md` for the stories (the `docs/` folder was removed later; it remains in the initial commit).
