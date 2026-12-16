# Test Plan and Results

Gherkin source: [tests/features/task-management.feature](../../tests/features/task-management.feature)

## Coverage

| Story | Gherkin scenarios | JUnit | Playwright |
|-------|-------------------|-------|------------|
| S1 Validation | blank title, unknown task | `TaskApiTest` | `task-api.spec.js` |
| S2 Priority | default, invalid | `TaskServiceTest`, `TaskApiTest` | `task-api.spec.js` |
| S3 Due date/overdue | outline (3 rows) | `TaskServiceTest` | `task-api.spec.js`, `task-ui.spec.js` |
| S4 Filter/search | combined filter | `TaskServiceTest` | `task-api.spec.js`, `task-ui.spec.js` |
| S5 Stats | summary | `TaskServiceTest` | `task-api.spec.js` |
| S6 UI | add/complete, validation, search | n/a | `task-ui.spec.js` |

The Gherkin file is the specification. The Playwright specs implement each scenario by name (they are not run through a Cucumber runner).

## Execution results (2026-12-16)

| Suite | Tool | Result |
|-------|------|--------|
| Unit and API | JUnit 5 via `mvnw package` | 13 passed, 0 failed |
| API and UI end-to-end | Playwright (Chromium) | 13 passed, 0 failed |

Raw artefacts in [reports/](reports/): surefire text reports, `playwright-junit.xml`, and the HTML report (`reports/playwright-report/index.html`).

## Not covered

- S7 timestamps are asserted only in `TaskServiceTest` (not Gherkin).
- No cross-browser, load or accessibility testing.
