# Architecture

## Context

```mermaid
flowchart LR
    U[User] --> B[Browser SPA]
    B -->|REST/JSON| A[Spring Boot todo-app]
    A --> D[(H2 file database)]
    T[Playwright tests] --> A
    T --> B
```

## Layers

```mermaid
flowchart TD
    C[TaskController] --> S[TaskService]
    S --> R[TaskRepository - Spring Data JPA]
    R --> DB[(H2)]
    C -.errors.-> E[GlobalExceptionHandler]
    S --> M[TaskMapper / DTOs]
```

## Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Framework | Spring Boot 4.2, Java 17 | Requested stack |
| Database | H2 file mode | Lightweight, no install |
| UI | Static HTML/JS served by Spring | No separate build, single deployable jar |
| Filtering | JPA Specifications | Composable optional filters |
| Schema | Hibernate `update` plus reference SQL in `db/` | Simple for a demo. Use Flyway for production |
| Testing | JUnit 5 + Playwright (Node) | JUnit for backend, Playwright for API and UI |

## Deployment

Single executable jar (`todo-app-*.jar`) run locally on port 8080. Data persisted in `./data/tododb`.
