# Low-Level Design

## Classes

```mermaid
classDiagram
    class Task {
        Long id
        String title
        String description
        boolean completed
        Priority priority
        LocalDate dueDate
        Instant createdAt
        Instant updatedAt
    }
    class Priority { <<enum>> LOW MEDIUM HIGH }
    class TaskRequest {
        String title
        String description
        Boolean completed
        Priority priority
        LocalDate dueDate
    }
    class TaskResponse {
        Long id
        String title
        String description
        boolean completed
        Priority priority
        LocalDate dueDate
        boolean overdue
        Instant createdAt
        Instant updatedAt
    }
    class TaskService {
        list(completed, priority, q) List~TaskResponse~
        get(id) TaskResponse
        create(req) TaskResponse
        update(id, req) TaskResponse
        setCompleted(id, value) TaskResponse
        delete(id)
        stats() TaskStats
    }
    TaskService --> TaskRepository
    TaskRepository --> Task
    Task --> Priority
```

## Rules

- `overdue = !completed && dueDate != null && dueDate.isBefore(today)`.
- `priority` defaults to MEDIUM when absent on create or update.
- `createdAt` set in `@PrePersist`, `updatedAt` in `@PrePersist` and `@PreUpdate`.
- List filter: `completed` equality, `priority` equality, `q` is `lower(title) like %q%` with `%`, `_` and `\` escaped.
- Sort: `dueDate` ascending with nulls last, then `id` ascending.
- Stats: single pass over all tasks (fine for demo scale).

## Sequence: create task

```mermaid
sequenceDiagram
    participant UI
    participant C as TaskController
    participant S as TaskService
    participant R as TaskRepository
    UI->>C: POST /api/tasks
    C->>C: validate TaskRequest
    C->>S: create(req)
    S->>R: save(task)
    R-->>S: Task
    S-->>C: TaskResponse
    C-->>UI: 201 + body
```
