# Baseline

Snapshot of the Todo Manager's requirements, architecture and known limitations before the SDLC pipeline ran any story. The phase subagents read these files as context. Nobody edits them.

| File | Holds |
|------|-------|
| `requirements.md` | The delivered task-management enhancements (AC-01 to AC-17) |
| `architecture.md` | Components, data flow and decisions of that system |
| `design-review.md` | Known limitations and risks of that system |

The plan, analysis, design and test documents for that first delivery lived in `docs/`. That folder was removed from the working tree on 2026-12-18 and remains in the initial commit `ea4c2ed`.

Work on each story lives in its own run folder, `workflow-runs/<run-id>/`: artifacts `01` to `08` plus `state.json`.
