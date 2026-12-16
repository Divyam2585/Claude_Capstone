# Implementation Plan

Branch: `feature/task-enhancements` (PR into `main`).

| Step | Work | Stories | Output |
|------|------|---------|--------|
| 1 | Extend `Task` entity: priority, dueDate, timestamps | S2, S3, S7 | Entity, SQL schema script |
| 2 | Introduce DTOs, `TaskService`, validation | S1 | Request/response DTOs, service |
| 3 | Global exception handler | S1 | Structured error responses |
| 4 | Filtering/search via JPA Specifications | S4 | Query support in repository |
| 5 | Stats endpoint | S5 | `/api/tasks/stats` |
| 6 | Static web UI | S6 | `index.html`, JS, CSS |
| 7 | JUnit tests | S8 | Service and API tests |
| 8 | Gherkin features and Playwright suite | S8 | `tests/` folder, HTML report |
| 9 | Build scripts, artefact, local deploy | all | `scripts/build.ps1`, `scripts/run.ps1` |
| 10 | Docs to Confluence | all | `docs/` pages |

## Risks

- Spring Boot 4.x test package changes: tests use `@SpringBootTest` with a random port to avoid dependence on moved test annotations.
- H2 file DB lock on restart: `AUTO_SERVER=TRUE` is set.

## Human-in-the-loop gates

Each step ends with a review gate (see `docs/07-assistant-workflow/workflow.md`).
