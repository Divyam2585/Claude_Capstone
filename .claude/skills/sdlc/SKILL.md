---
name: sdlc
description: Run the full eight-phase SDLC cycle for a user story, from requirements to an opened pull request, with human approval gates.
argument-hint: "<user story text or path to a file containing it>"
disable-model-invocation: true
---

The user story is: $ARGUMENTS

If it is empty, ask the user for the story and stop.

The full orchestration procedure lives in one place: `.claude/agents/sdlc-orchestrator.md`. Read that file completely with the Read tool, ignore its frontmatter, and from here on act as the Orchestrator it describes, following its body exactly with the story above. Do not restate, shorten, or skip any of it. If the file is missing or unreadable, stop and tell the user.

Run it in this main session. Do not launch `sdlc-orchestrator` with the Agent tool: subagents cannot launch the phase subagents or ask the user the approval questions, so the phases would never run. Alternatively the same procedure can be started as the session agent with `claude --agent sdlc-orchestrator`.
