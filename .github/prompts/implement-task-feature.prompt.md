---
description: "Implement or improve a task-manager feature while preserving the existing API contract and demo boundaries"
name: "Implement Task Feature"
agent: "agent"
---

Read [requirements.md](../../requirements.md), [architecture.md](../../architecture.md), and [design-review.md](../../design-review.md). Implement the requested task-manager feature using the existing Spring Boot and static-UI patterns.

- Preserve validation, the structured error shape, priority defaults, the overdue rule, and the filter and sort behavior.
- Keep the controller → service → repository layering and return DTOs, not entities.
- Escape user-controlled strings when rendering HTML in the UI.
- Keep the demo limits clear: no authentication, local H2 database; do not imply production readiness.
- Add focused tests for the changed behavior and its error and edge cases: JUnit, plus a Gherkin scenario and Playwright spec when the API or UI changes.
- Run `cd todo-app && ./mvnw --batch-mode test` (PowerShell: `.\mvnw.cmd -B test`) and report actual results. Update the related documentation when behavior changes.
