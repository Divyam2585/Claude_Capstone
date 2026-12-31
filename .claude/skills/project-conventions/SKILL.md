---
name: project-conventions
description: Code, security and test conventions of the Todo task manager (Spring Boot, Java 17) and the commands that check them. Use when designing, planning, implementing, reviewing or verifying a change to todo-app.
---

# Project conventions

## Layering and API
- Keep `TaskController` → `TaskService` → `TaskRepository`. No repository calls from the controller.
- Validate input with Bean Validation on `TaskRequest`.
- Return errors through `GlobalExceptionHandler` in the shape `{status, error, message, fieldErrors[]}`.
- Add no dependency unless the story requires it.

## UI
- Escape every user-controlled string before inserting it into HTML in `todo-app/src/main/resources/static/`.

## Demo limits (state them, do not fix them silently)
- No authentication (single-user demo).
- The H2 file database is for local use.
- Statistics are computed in memory.

## Tests and checks
- JUnit tests under `todo-app/src/test/java`.
- When API or UI behavior changes, also add a Gherkin scenario in `tests/features/` and Playwright specs in `tests/e2e/`.
- Unit tests: `cd todo-app && ./mvnw --batch-mode test` (PowerShell: `.\mvnw.cmd -B test`).
- Playwright suite: `scripts/build.ps1`, then `scripts/test-e2e.ps1`.
- Report the exact command and result. Never claim a check passed that was not run.
