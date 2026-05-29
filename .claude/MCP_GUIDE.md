# MCP Server Guide

## Active Servers

- `context7` — up-to-date library docs (lookups for `openai`, `google-genai`, `ollama`, `Pillow`, `pandas`, `pytest` SDK reference)
- `filesystem` — sandboxed access to this project's root

## Managing Context Budget

MCP servers consume context even when idle. For optimal performance:

1. **Disable web search** when doing pure code editing sessions
2. **Disable database MCPs** when not working on data layer (none configured here yet)
3. **Disable GitHub MCP** when working offline or on local-only tasks (none configured here yet)
4. **Keep context7** always enabled (documentation lookups are lightweight)

### How to Toggle
In Claude Code settings → Search and tools:
- Toggle individual MCP servers on/off per conversation
- Or edit `.mcp.json` (project root) to comment out server blocks

## Adding New Servers
Manually add to `.mcp.json` (project root):
```json
{
  "server-name": {
    "command": "npx",
    "args": ["-y", "@scope/mcp-server@latest"]
  }
}
```

## Servers worth adding later

- **github** — if you push this repo to GitHub for backup/coordination, add the github MCP server for PR/issue management.
- **sqlite** — if you decide to track per-run results in a local SQLite DB instead of `outputs/*/cost.json`, add the sqlite MCP server.
