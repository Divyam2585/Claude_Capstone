# Project Guidelines

- Read [requirements.md](../requirements.md), [architecture.md](../architecture.md), and [design-review.md](../design-review.md) before changing task behavior.
- Keep the demo limitations clear: there is no authentication (single-user demo), the H2 file database is for local use, and statistics are computed in memory.
- Keep the layering `TaskController` → `TaskService` → `TaskRepository`. Validate input with Bean Validation on `TaskRequest` and return errors through `GlobalExceptionHandler` in the `{status, error, message, fieldErrors[]}` shape.
- Escape user-controlled strings before inserting them into HTML in `todo-app/src/main/resources/static/`.
- Run `cd todo-app && ./mvnw --batch-mode test` after Java or UI changes (PowerShell: `.\mvnw.cmd -B test`). When API or UI behavior changes, also run the Playwright suite with `scripts/build.ps1` then `scripts/test-e2e.ps1`.
- GitHub Actions must remain read-only and use Java 17.
- For cross-phase work, follow [SDLC-PIPELINE.md](../SDLC-PIPELINE.md) and use SDLC Orchestrator with its phase specialists, matching prompts, and skills.
- Pause for human approval at the pipeline gates; never commit, push, deploy, or open a PR without explicit approval. Once the final gate approves a story's PR, the PR Preparation Agent raises it via `python3 scripts/pr/raise_pr.py --approved` (`py -3` on Windows if `python3` is missing) and never with raw git or `gh` commands.
