---
name: pr-template
description: Pull request description template and reviewer checklist. Use when preparing a PR body.
---

## Summary

Describe the task-manager behavior added or changed and the story it supports (for example US-101).

## Author Profile

[GitHub profile: @Divyam2585](https://github.com/Divyam2585)

## Changes Made

- List the implementation, test and documentation files changed, with a short reason for each.

## Test Evidence

- `cd todo-app && ./mvnw --batch-mode verify`:
- Playwright suite (`scripts/test-e2e.ps1`), if API or UI behavior changed:

## Known Limitations

- No authentication; single-user demo.
- Schema is managed by Hibernate `update`; use Flyway or Liquibase for production.
- Statistics are computed in memory.
- List any additional limitations or “Not Found” behavior.

## Reviewer Checklist

- [ ] Title is required (1 to 100 characters) and description is at most 500; invalid requests return 400 with `{status, error, message, fieldErrors[]}`.
- [ ] An unknown task id returns 404 with the same error shape.
- [ ] Priority is LOW, MEDIUM or HIGH and defaults to MEDIUM; an invalid value returns 400.
- [ ] `dueDate` is optional and `overdue` is true only for an uncompleted task whose due date is before today.
- [ ] Filters `completed`, `priority` and `q` combine with AND; results are sorted by due date (nulls last), then id.
- [ ] `/api/tasks/stats` totals are consistent with the task list.
- [ ] The web UI can still list, add, edit, complete and delete tasks, and marks overdue ones; user-entered text is escaped.
- [ ] `./mvnw --batch-mode verify` passes, and the Playwright suite passes or its absence is explained.
