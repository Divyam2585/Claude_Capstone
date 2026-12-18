# Architecture

Snapshot of the system before the SDLC pipeline ran any story. Read it as context; do not edit it. Later changes are in each story's `workflow-runs/<run-id>/02-architecture.md` and in the code. More detail was in `docs/03-design/` (high-level design, low-level design, wireframes), removed on 2026-12-18 and kept in the initial commit `ea4c2ed`.

## Baseline architecture

### Context

```mermaid
flowchart LR
    U[User] --> B[Browser UI]
    B -->|REST/JSON| A[Spring Boot todo-app]
    A --> D[(H2 file database)]
    T[Playwright tests] --> A
    T --> B
```

### Layers

```mermaid
flowchart TD
    C[TaskController] --> S[TaskService]
    S --> R[TaskRepository - Spring Data JPA]
    R --> DB[(H2)]
    C -.errors.-> E[GlobalExceptionHandler]
    C --> DTO[TaskRequest / TaskResponse / TaskStats / ApiError]
```

### Package layout

All Java code is under `todo-app/src/main/java/com/capstone/todo/`:

| Package | Content |
|---------|---------|
| `controller` | `TaskController`, the REST endpoints under `/api/tasks` |
| `service` | `TaskService`, business rules (priority default, overdue, filters, statistics) |
| `repository` | `TaskRepository`, Spring Data JPA access |
| `model` | `Task` entity and `Priority` enum |
| `dto` | `TaskRequest`, `TaskResponse`, `TaskStats`, `ApiError` |
| `exception` | `TaskNotFoundException`, `GlobalExceptionHandler` |
| `config` | `ClockConfig` (injectable clock for the overdue rule) |

The browser UI is static HTML, CSS and JavaScript in `todo-app/src/main/resources/static/`, served by Spring.

### Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Framework | Spring Boot, Java 17 | Requested stack |
| Database | H2 file mode | Lightweight, no install |
| UI | Static HTML/JS served by Spring | No separate build, single deployable jar |
| Filtering | JPA Specifications | Composable optional filters |
| Schema | Hibernate `update` plus reference SQL in `db/` | Simple for a demo. Use Flyway for production |
| Testing | JUnit 5 and Playwright (Node) | JUnit for backend, Playwright for API and UI |

### Deployment

Single executable jar (`todo-app-*.jar`) run locally on port 8080. Data is persisted in `todo-app/data/` (H2 file database).

### Scope boundaries

No authentication, no multi-user data, no external services.
