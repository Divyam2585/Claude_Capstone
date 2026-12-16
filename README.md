# Todo Manager: Claude Code SDLC Capstone

Spring Boot (Java 17) task manager with an AI-driven, human-gated SDLC pipeline. A user story goes through requirements, architecture, design review, planning, implementation, code review, verification and a pull request, with an approval gate between phases. The pipeline runs from Claude Code (`/sdlc`) and from Copilot (SDLC Orchestrator).

This repository starts from the finished task-management enhancements: validation and structured errors, priority, due dates and overdue flag, filtering and search, statistics, a web UI and tests.

## Layout

| Path | Content |
|------|---------|
| `todo-app/` | Spring Boot application (REST API and static UI) |
| `db/` | Reference schema and sample data (H2) |
| `tests/` | Gherkin features and Playwright suite |
| `scripts/` | Build, run and E2E scripts (PowerShell); `hooks/`, `pr/` and `story/` pipeline scripts (Python) |
| `docs/` | Analysis, plan, design, review, testing, deployment, assistant workflow |
| `.claude/` | Claude Code subagents (`agents/`) and the `/sdlc` command (`skills/sdlc/`) |
| `.github/` | Copilot agents, prompts, skills and hooks, PR template, CI workflow |
| `stories/` | User stories to feed the pipeline |
| `requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md` | Living pipeline documents, one section per story |
| `SDLC-PIPELINE.md` | Phases, gates, retries and PR publishing |

## Prerequisites

- JDK 17+
- Node.js 18+ (E2E tests only)
- Python 3 (pipeline scripts). On Windows use the launcher: `py -3`.
- Claude Code (`claude`) for `/sdlc`; `git`; `gh` (optional, for raising PRs)

Maven is not required; the Maven wrapper is included.

## Build and test

```powershell
.\scripts\build.ps1        # compiles, runs 13 JUnit tests, builds todo-app/target/todo-app-0.0.1-SNAPSHOT.jar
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
| GET | `/api/tasks/{id}` | 404 with JSON error if missing |
| POST | `/api/tasks` | `title` required (max 100); `priority` LOW/MEDIUM/HIGH (default MEDIUM); optional `dueDate` |
| PUT | `/api/tasks/{id}` | Replaces the task |
| PATCH | `/api/tasks/{id}/complete?value=true` | Set completion |
| DELETE | `/api/tasks/{id}` | 204 |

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

Inside Claude Code, run `/sdlc` followed by the story text or a file path:

```
/sdlc stories/US-101.txt
```

Copy `stories/TEMPLATE.txt` to write a story. Claude pauses for your approval at each gate and raises the PR only after you accept the final gate. See [SDLC-PIPELINE.md](SDLC-PIPELINE.md) for the phases, retries and the PR script, and [stories/README.md](stories/README.md) for the story format.

## Project guide

- [requirements.md](requirements.md): stories and acceptance criteria (the baseline is AC-01 to AC-17)
- [architecture.md](architecture.md): components, data flow, decisions
- [design-review.md](design-review.md): reviewed decisions and limitations
- [impl-plan.md](impl-plan.md): dependency-ordered delivery plan
- [SDLC-PIPELINE.md](SDLC-PIPELINE.md): the eight-phase cycle and approval gates
- [CHANGELOG.md](CHANGELOG.md): project changes
- [mcp.md](mcp.md): optional Jira MCP setup
- [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md): PR description and reviewer checklist
- [docs/07-assistant-workflow/workflow.md](docs/07-assistant-workflow/workflow.md): the CodeMie assistant workflow, and [integration-checklist.md](docs/07-assistant-workflow/integration-checklist.md) for the Jira, Confluence, GitHub and CodeMie steps that need account access

## Known limitations

- No authentication; single-user demo.
- Schema managed by Hibernate `update`; use Flyway or Liquibase for production.
- Stats are computed in memory.
- The pipeline's lifecycle hooks (`.github/hooks/`) are for Copilot; Claude Code does not read them.
