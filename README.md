# Todo Manager: Claude Code SDLC Capstone

Spring Boot (Java 17) task manager with an AI-driven, human-gated SDLC pipeline. A user story goes through requirements, architecture, design review, planning, implementation, code review, verification and a pull request, with an approval gate between phases. The pipeline runs from Claude Code (`/sdlc`); this repository is Claude Code only.

This repository starts from the finished task-management enhancements: validation and structured errors, priority, due dates and overdue flag, filtering and search, statistics, a web UI and tests.

## Layout

| Path | Content |
|------|---------|
| `todo-app/` | Spring Boot application (REST API and static UI) |
| `db/` | Reference schema and sample data (H2) |
| `tests/` | Gherkin features and Playwright suite |
| `scripts/` | Build, run and E2E scripts (PowerShell); the `pr/` pipeline script (Python) |
| `.claude/` | Claude Code setup: orchestrator and phase subagents (`agents/`), the gate guards and run-state helper (`hooks/`), the `/sdlc` and `task-feature` skills with the artifact templates, PR template and baseline (`skills/`), the one repository PRs go to (`publish.json`), and `settings.json` (hooks and `.env` read deny) |
| `CLAUDE.md` | Project instructions Claude Code loads every session |
| `workflow-runs/` | One folder per `/sdlc` run (artifacts `01` to `08` and `state.json`), committed with the PR as evidence |
| `.claude/skills/sdlc/baseline/` | Read-only snapshot of the app's requirements, architecture and known limitations before any story |
| `SDLC-PIPELINE.md` | Phases, gates, retries and PR publishing |

## Prerequisites

- JDK 17+
- Node.js 18+ (E2E tests only)
- Python 3 (pipeline scripts). On Windows use the launcher: `py -3`.
- Claude Code (`claude`) for `/sdlc`, with the `atlassian` MCP server signed in (`/mcp`), because stories are read from Jira; `git`; `gh` (optional, for raising PRs)

Maven is not required; the Maven wrapper is included.

## Build and test

```powershell
.\scripts\build.ps1        # compiles, runs 79 JUnit tests, builds todo-app/target/todo-app-0.0.1-SNAPSHOT.jar
.\scripts\test-e2e.ps1     # runs 13 Playwright tests, HTML report in tests/playwright-report
```

Or directly with Maven: `cd todo-app && ./mvnw --batch-mode verify` (PowerShell: `.\mvnw.cmd -B verify`).

## Run locally

```powershell
.\scripts\run.ps1
```

Open http://localhost:8080. Data is stored in `todo-app/data/` (H2 file database). Health: http://localhost:8080/actuator/health.

## API

| Method | Path | Notes |
|--------|------|-------|
| GET | `/api/tasks?completed=&priority=&q=` | Filters combine with AND; sorted by due date, nulls last |
| GET | `/api/tasks/stats` | total, completed, pending, overdue, byPriority |
| GET | `/api/tasks/recent?limit=` | Most recently updated tasks first (equal `updatedAt`: higher id first), completed tasks included; default 5, `limit` 1 to 50; 400 for any other `limit` |
| GET | `/api/tasks/{id}` | 404 with JSON error if missing |
| POST | `/api/tasks` | `title` required (max 100); `priority` LOW/MEDIUM/HIGH (default MEDIUM); optional `dueDate` |
| PUT | `/api/tasks/{id}` | Replaces the task |
| PATCH | `/api/tasks/{id}/complete?value=true` | Set completion |
| DELETE | `/api/tasks/{id}` | 204 |

Example response of `GET /api/tasks/recent?limit=3` (captured from the running app and formatted for reading; the task updated last comes first):

```json
[
  {
    "id": 2,
    "title": "Review pull requests (urgent)",
    "description": null,
    "completed": true,
    "priority": "HIGH",
    "dueDate": null,
    "overdue": false,
    "createdAt": "2026-12-19T11:03:06.798657Z",
    "updatedAt": "2026-12-19T11:03:09.133128Z"
  },
  {
    "id": 3,
    "title": "Plan the sprint",
    "description": "Pick stories for next week",
    "completed": false,
    "priority": "LOW",
    "dueDate": null,
    "overdue": false,
    "createdAt": "2026-12-19T11:03:07.934616Z",
    "updatedAt": "2026-12-19T11:03:07.934616Z"
  },
  {
    "id": 1,
    "title": "Write status report",
    "description": "Weekly report for the team",
    "completed": false,
    "priority": "HIGH",
    "dueDate": "2026-12-30",
    "overdue": false,
    "createdAt": "2026-12-19T11:03:05.530934Z",
    "updatedAt": "2026-12-19T11:03:05.530934Z"
  }
]
```

Errors: `{status, error, message, fieldErrors[]}`.

## One-time setup for the pipeline

The pipeline needs a Git history with `main` pushed to GitHub, because every story branches from an up-to-date `main` and ends in a pull request.

1. Create an empty repository on GitHub.
2. Commit and push this folder:

   ```bash
   git add -A
   git commit -m "Initial commit: Todo Manager with SDLC pipeline"
   git remote add origin https://github.com/<your-user>/<your-repo>.git
   git push -u origin main
   ```

3. Let the pipeline open PRs: run `gh auth login`, or set `GITHUB_TOKEN` with pull-request write access. Without either, the branch is still pushed and you get a compare link.
4. Check Python: `py -3 --version` (Windows) or `python3 --version`.

## Run the pipeline

```bash
git switch main && git pull
claude
```

Stories are written in Jira (project KAN) and read from there; the pipeline does not read story files from the repository. Inside Claude Code, run `/sdlc` followed by the Jira issue key:

```
/sdlc KAN-4
```

Claude pauses for your approval at each gate and raises the PR only after you accept the final gate. See [SDLC-PIPELINE.md](SDLC-PIPELINE.md) for the phases, retries, the PR script and the story format.

## Project guide

- [.claude/skills/sdlc/baseline/](.claude/skills/sdlc/baseline/README.md): the app's starting requirements (AC-01 to AC-17), architecture and known limitations
- [workflow-runs/](workflow-runs/): each story's requirements, design, plan, review and verification, one folder per run
- [SDLC-PIPELINE.md](SDLC-PIPELINE.md): the eight-phase cycle and approval gates
- [CHANGELOG.md](CHANGELOG.md): project changes
- [mcp.md](mcp.md): Jira MCP setup (stories are read from Jira)
- [.claude/skills/sdlc/pr-template.md](.claude/skills/sdlc/pr-template.md): PR description and reviewer checklist
- [CLAUDE.md](CLAUDE.md): project conventions Claude Code follows
- [.claude/publish.json](.claude/publish.json): the repository and base branch PRs are published to; `scripts/pr/raise_pr.py` refuses any other `origin`

## Known limitations

- No authentication; single-user demo.
- Schema managed by Hibernate `update`; use Flyway or Liquibase for production.
- Stats are computed in memory.
- The hooks call `py -3` (the Windows Python launcher), in `.claude/settings.json` and in the frontmatter of the four subagents that have a shell. On macOS or Linux, change those commands to `python3`.
- Hook guards keep the pipeline in order (no phase before its gate is approved, no raw `git push` or `gh pr create`). They are guardrails, not a security boundary; see "Gate enforcement" in [SDLC-PIPELINE.md](SDLC-PIPELINE.md). Check them with `py -3 .claude/hooks/test_guards.py`.
- There is no CI workflow in this repository; `scripts/pr/raise_pr.py` runs `mvnw verify` before it opens a PR.
