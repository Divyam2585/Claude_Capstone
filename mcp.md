# Jira MCP setup

The pipeline reads every story from Jira (project KAN) through the `atlassian` MCP server. There is no file-based fallback: if the server is not signed in, the orchestrator stops and asks you to connect it.

Before connecting a work Jira site, confirm your organization allows the Atlassian MCP endpoint.

## Configuration

The server is declared in [`.mcp.json`](.mcp.json), which Claude Code reads from the project root and asks you to approve the first time:

```json
{
  "mcpServers": {
    "atlassian": {
      "url": "https://mcp.atlassian.com/v2/mcp",
      "type": "http"
    }
  }
}
```

It holds no credential. Sign-in is OAuth in your browser, so there is no token to store.

## Connect

1. Start Claude Code in this repository and approve the project's `atlassian` server when asked.
2. Run `/mcp`, choose `atlassian`, and sign in. It should report that it is signed in and connected.
3. Check it with a read-only request for a story you can see, for example by starting the orchestrator with `KAN-4`, which reads the issue and shows its summary before doing anything else.

## What the pipeline does with Jira

- It reads one issue per run (`getJiraIssue`). When it picks the story up it moves the issue to In Progress. After the PR is raised it adds one comment (phases done, artifacts, review and verification results, PR link) and moves the issue to Done. It never creates or edits issues. If a status move or comment fails, it tells you and carries on.
- Subagents cannot reach Jira; the orchestrator passes them the story text it read.
- The story format is in "Provide the story from Jira" in [SDLC-PIPELINE.md](SDLC-PIPELINE.md).

Never paste credentials into chat or commit them to the repository. If a token was exposed, revoke it and create a replacement.
