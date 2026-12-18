---
name: task-feature
description: Implement and check changes to the task manager: task CRUD, validation, priority, due dates, filters and search, statistics, and the web UI. Use for a single feature outside the full SDLC cycle.
argument-hint: "<task-manager feature or acceptance criterion>"
---

Implement the requested task-manager feature: $ARGUMENTS

1. Read `.claude/skills/sdlc/baseline/` (starting requirements, architecture and known limitations). If the feature extends a story built through the pipeline, read that story's artifacts in `workflow-runs/<run-id>/` too.
2. Work out which acceptance criterion the change affects.
3. Keep to the existing split: REST API and persistence in `todo-app/src/main/java/com/capstone/todo/` (controller, service, repository, dto, exception, model), and the browser UI in `todo-app/src/main/resources/static/`. Keep the controller → service → repository layering and return DTOs, not entities.
4. Keep input validation on `TaskRequest`, errors in the `{status, error, message, fieldErrors[]}` shape through `GlobalExceptionHandler`, the priority default of MEDIUM, the overdue rule (not completed and due date before today), and the filter and sort behavior.
5. Escape any untrusted value before it goes into HTML, and show missing or invalid data instead of hiding it.
6. Keep the demo limits clear: no authentication, local H2 database; do not imply production readiness.
7. Add or update focused tests for the changed behavior and its error and edge cases: JUnit in `todo-app/src/test/java/`, plus a Gherkin scenario in `tests/features/` and a Playwright spec in `tests/e2e/` when the API or UI changes.
8. Run `cd todo-app && ./mvnw --batch-mode test` (PowerShell: `.\mvnw.cmd -B test`) and report the command and what it actually returned. For API or UI changes, also build with `scripts/build.ps1` and run `scripts/test-e2e.ps1`.
9. If behavior or scope changed, update the README and design docs.

Do not commit, push or open a PR from this skill.
