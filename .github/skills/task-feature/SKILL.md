---
name: task-feature
description: "Implement and check changes to the task manager: task CRUD, validation, priority, due dates, filters and search, statistics, and the web UI."
argument-hint: "Task-manager feature or acceptance criterion"
---

# Task feature

1. Read [requirements.md](../../../requirements.md), [architecture.md](../../../architecture.md) and [design-review.md](../../../design-review.md).
2. Work out which acceptance criterion the change affects.
3. Keep to the existing split: REST API and persistence in `todo-app/src/main/java/com/capstone/todo/` (controller, service, repository, dto, exception, model), and the browser UI in `todo-app/src/main/resources/static/`.
4. Keep input validation on `TaskRequest`, errors in the `{status, error, message, fieldErrors[]}` shape through `GlobalExceptionHandler`, the priority default of MEDIUM, and the overdue rule (not completed and due date before today).
5. Escape any untrusted value before it goes into HTML, and show missing or invalid data instead of hiding it.
6. Add or update tests: JUnit in `todo-app/src/test/java/`, Gherkin scenarios in `tests/features/`, Playwright specs in `tests/e2e/`.
7. Run `cd todo-app && ./mvnw --batch-mode test` (PowerShell: `.\mvnw.cmd -B test`) and report the command and what it actually returned. For API or UI changes, also build with `scripts/build.ps1` and run `scripts/test-e2e.ps1`.
8. If behavior or scope changed, update the README and design docs.
