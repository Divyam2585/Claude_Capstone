# Requirements

Snapshot of the requirements for the delivered task-management enhancements, before the SDLC pipeline ran any story. Read it as context; do not edit it. Each story's requirements are saved per run in `workflow-runs/<run-id>/01-requirements.md`. The baseline acceptance criteria are AC-01 to AC-17.

## Baseline: Task Management Enhancements (already implemented)

This section records what the task manager does today, so later stories have something to refer to. It is not a new story. **Source:** `docs/01-analysis/jira-backlog.md` (stories S1 to S8; removed on 2026-12-18, kept in the initial commit `ea4c2ed`) and `README.md`; the behavior is implemented in `todo-app/`.

### User story

As a task owner, I want to prioritise, schedule, find and visualise my tasks, so that I can manage my work effectively.

### Functional requirements

- **FR-1 Validation and structured errors (S1).** Title is required (1 to 100 characters); description is at most 500. Invalid requests return HTTP 400 with `{status, error, message, fieldErrors[]}`. An unknown task id returns HTTP 404 with the same error shape.
- **FR-2 Priority (S2).** Priority is LOW, MEDIUM or HIGH; the default is MEDIUM; an invalid value returns HTTP 400.
- **FR-3 Due date and overdue (S3).** `dueDate` is an optional ISO date. A response carries `overdue = true` when the task is not completed and `dueDate` is before today.
- **FR-4 Filter and search (S4).** `GET /api/tasks` accepts optional `completed`, `priority` and `q` (title contains, case-insensitive). Filters combine with AND. Results are sorted by due date (nulls last), then id.
- **FR-5 Statistics (S5).** `GET /api/tasks/stats` returns total, completed, pending, overdue, and counts per priority.
- **FR-6 Web UI (S6).** The page at `/` lists tasks and allows add, edit, complete and delete; filtering by status and priority; searching by title; overdue tasks are visually marked.
- **FR-7 Timestamps (S7).** `createdAt` is set on create and `updatedAt` is refreshed on every update.
- **FR-8 Basic task API (baseline v1).** Create, read (one and list), replace, set completion and delete tasks through `/api/tasks` (see the API table in `README.md`).

### Non-functional requirements

- Java 17 and Spring Boot, built with Maven; no authentication (single-user demo).
- Data is stored in an H2 file database; the schema is managed by Hibernate `update`.
- Automated tests cover the behavior above: JUnit for service and API, Gherkin feature files, and Playwright API and UI tests (S8).

### Acceptance criteria

- **AC-01:** Title is required and limited to 1 to 100 characters; description is limited to 500 characters.
- **AC-02:** Invalid requests return HTTP 400 with `{status, error, message, fieldErrors[]}`.
- **AC-03:** An unknown task id returns HTTP 404 with the same error shape.
- **AC-04:** Priority accepts LOW, MEDIUM and HIGH, and defaults to MEDIUM.
- **AC-05:** An invalid priority returns HTTP 400.
- **AC-06:** `dueDate` is optional and must be an ISO date.
- **AC-07:** `overdue` is true when the task is not completed and `dueDate` is before today, and false otherwise.
- **AC-08:** `GET /api/tasks` filters by `completed`, `priority` and `q` (title contains, case-insensitive).
- **AC-09:** Filters combine with AND; results are sorted by due date (nulls last), then id.
- **AC-10:** `GET /api/tasks/stats` returns total, completed, pending, overdue and counts per priority.
- **AC-11:** The page at `/` lists tasks and supports add, edit, complete and delete.
- **AC-12:** The UI filters by status and priority and searches by title.
- **AC-13:** Overdue tasks are visually marked in the UI.
- **AC-14:** `createdAt` is set on create and `updatedAt` is refreshed on every update.
- **AC-15:** Gherkin feature files cover S1 to S6.
- **AC-16:** Playwright API and UI tests run against the running app and produce an HTML report.
- **AC-17:** JUnit tests cover service and API behavior.

New stories continue from **AC-18**.

### Out of scope (baseline)

- Authentication, roles and multi-user data.
- Production schema migration (Flyway or Liquibase).
- Persisted or precomputed statistics.
