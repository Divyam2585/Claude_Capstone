# Changelog

## SDLC pipeline for the Todo task manager

- Add an eight-phase SDLC pipeline: Claude Code subagents under `.claude/agents/` driven by the `/sdlc` command in `.claude/skills/sdlc/`, and matching Copilot agents, prompts and skills under `.github/`.
- Add `scripts/pr/raise_pr.py`, which verifies with the Maven wrapper in `todo-app/`, scans for secrets, and commits, pushes and opens a pull request labelled `ai-generated`, only after the final approval gate.
- Add `scripts/story/read_story.py` so a story can be read from a `.txt`, `.md` or `.docx` file in `stories/`.
- Add Copilot lifecycle hooks, a PR template, and GitHub Actions CI that runs `mvnw verify` on Java 17.
- Add baseline `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` describing the existing task manager.

## Task management enhancements

- Validate task input and return structured errors; add priority, due date with an overdue flag, filtering and search, statistics, created and updated timestamps, and a web UI.
- Add JUnit tests, Gherkin features and a Playwright suite. See `docs/01-analysis/jira-backlog.md` for the stories.
