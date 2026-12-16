# High-Level Design

## Modules

| Module | Responsibility |
|--------|----------------|
| `controller` | HTTP mapping, request validation, status codes |
| `service` | Business rules: defaults, overdue calculation, filtering, stats |
| `repository` | Persistence and specification-based queries |
| `model` | JPA entity `Task`, enum `Priority` |
| `dto` | `TaskRequest`, `TaskResponse`, `TaskStats`, `ApiError` |
| `exception` | `TaskNotFoundException`, `GlobalExceptionHandler` |
| `static` | Single-page UI |

## REST API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/tasks?completed=&priority=&q=` | List with optional filters |
| GET | `/api/tasks/{id}` | Get one |
| POST | `/api/tasks` | Create |
| PUT | `/api/tasks/{id}` | Replace |
| PATCH | `/api/tasks/{id}/complete?value=true` | Toggle completion |
| DELETE | `/api/tasks/{id}` | Delete |
| GET | `/api/tasks/stats` | Summary counts |

## Data model

```mermaid
erDiagram
    TASKS {
        bigint id PK
        varchar title
        varchar description
        boolean completed
        varchar priority
        date due_date
        timestamp created_at
        timestamp updated_at
    }
```

## Error contract

```json
{
  "status": 400,
  "error": "Bad Request",
  "message": "Validation failed",
  "fieldErrors": [{"field": "title", "message": "must not be blank"}]
}
```
