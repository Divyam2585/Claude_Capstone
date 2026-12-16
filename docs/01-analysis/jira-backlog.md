# Jira Backlog (project: mm-learning-group-1)

Ready to create or import in Jira. Jira key assignment happens on creation. Update the `Jira Key` column afterwards.

## Epic

**EPIC: Task Management Enhancements for todo-app**
As a task owner, I want to prioritise, schedule, find and visualise my tasks, so that I can manage my work effectively.

## Stories

| ID | Summary | Gap | Priority | Jira Key |
|----|---------|-----|----------|----------|
| S1 | Validate task input and return structured errors | G1, G2 | High | |
| S2 | Assign a priority to a task | G3 | High | |
| S3 | Set a due date and see overdue tasks | G4 | High | |
| S4 | Filter and search tasks | G5 | High | |
| S5 | View task statistics | G6 | Medium | |
| S6 | Manage tasks from a web UI | G7 | Medium | |
| S7 | Track created and updated timestamps | G8 | Low | |
| S8 | Automated test coverage (Gherkin, API, E2E) | G9 | High | |

## Story details and acceptance criteria

### S1 Validate task input and return structured errors
As an API client, I want invalid requests rejected with clear messages, so that I can correct them.
- Title is required, 1 to 100 characters. Description is at most 500 characters.
- Invalid requests return HTTP 400 with `{status, error, message, fieldErrors[]}`.
- Unknown task id returns HTTP 404 with the same error shape.

### S2 Assign a priority
- Priority is one of LOW, MEDIUM, HIGH. Default is MEDIUM.
- Invalid priority returns HTTP 400.

### S3 Due date and overdue
- Optional `dueDate` (ISO date).
- Response includes `overdue = true` when the task is not completed and `dueDate` is before today.

### S4 Filter and search
- `GET /api/tasks` accepts optional `completed`, `priority`, `q` (title contains, case-insensitive).
- Filters combine with AND. Results are sorted by due date (nulls last), then id.

### S5 Statistics
- `GET /api/tasks/stats` returns total, completed, pending, overdue, and counts per priority.

### S6 Web UI
- Page at `/` lists tasks and allows add, edit, complete, delete.
- UI allows filtering by status and priority and searching by title.
- Overdue tasks are visually marked.

### S7 Timestamps
- `createdAt` set on create, `updatedAt` refreshed on every update.

### S8 Automated tests
- Gherkin feature files cover S1 to S6.
- Playwright API and UI tests execute against the running app and produce an HTML report.
- JUnit tests cover service and API behaviour.

## Sub-tasks (per story)

Design, Implement, Unit test, Gherkin and Playwright test, Code review, Documentation.
