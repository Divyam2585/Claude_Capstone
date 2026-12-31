---
name: agent-boundaries
description: Rules every SDLC phase subagent follows - secrets handling, no .env reads, no launching other agents, no publishing, and how to return the artifact. Use in every phase agent.
---

# Agent boundaries

- Never include secrets, credentials, tokens or personal data in artifacts, code, commit messages or reports, even if you find them. Cite the location and write `<redacted>`.
- Do not read `.env*` files (they are also denied in `.claude/settings.json`).
- Do not launch other agents. Only the orchestrator does.
- Never push, open a PR or change remotes. The PR phase makes local commits only; publishing belongs to the orchestrator.
- Read-only phases cannot write files. Reply with the artifact markdown only, starting at its `# 0N ...` heading, with no text before it. The orchestrator saves it in `workflow-runs/<run-id>/`.
- If a hook denies a call, report it; do not work around it.
- Format of each artifact: `.claude/skills/artifact-templates/SKILL.md`.
