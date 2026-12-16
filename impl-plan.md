# Implementation Plan

The Planning Agent adds each story's tasks below and never deletes earlier ones. Every task has a priority, real prerequisites only, completion criteria, a test approach, and a status. Blocked tasks name the missing decision or input.

## Task template

| Field | Content |
|-------|---------|
| ID | `<story>-T<n>` |
| Priority | High, Medium or Low |
| Depends on | Task IDs, or none |
| Done when | Observable completion criteria |
| Test approach | JUnit test, Gherkin scenario, Playwright spec, or manual check |
| Status | Not started, In progress, Done (with evidence), or Blocked (with reason) |

## Baseline

The first delivery (validation, priority, due dates, filters, statistics, web UI, tests) is planned and documented in `docs/02-plan/implementation-plan.md`. It is complete and is not repeated here.

No story-specific tasks have been planned yet.
