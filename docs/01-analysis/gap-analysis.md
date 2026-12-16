# Gap Analysis: todo-app v1

Baseline: Spring Boot REST API with basic task CRUD (`title`, `description`, `completed`) and no UI.

| # | Gap observed in v1 | Impact | Enhancement |
|---|--------------------|--------|-------------|
| G1 | No input validation; blank titles accepted | Bad data | Bean validation + consistent error responses |
| G2 | Errors return empty 404 / raw 500 bodies | Hard for clients to react | Global exception handler with JSON error body |
| G3 | No priority | Cannot rank work | `priority` (LOW/MEDIUM/HIGH) |
| G4 | No due date | Cannot track deadlines | `dueDate` + computed `overdue` flag |
| G5 | List returns everything, no filter or search | Unusable as list grows | Filter by status/priority, keyword search on title |
| G6 | No summary view | No overview of progress | `/api/tasks/stats` endpoint |
| G7 | No user interface | Not usable by non-developers | Single-page UI served from the app |
| G8 | No audit timestamps | No traceability | `createdAt`, `updatedAt` |
| G9 | Only a context-load test | No regression safety | Unit/integration tests, Gherkin scenarios, Playwright E2E |

## Prioritisation (MoSCoW)

- Must: G1, G2, G3, G4, G5, G9
- Should: G6, G7
- Could: G8
