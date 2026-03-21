# Copilot CLI MCP Server Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers

## Configuration File

Plugin MCP servers are configured in `.mcp.json` at the plugin root,
referenced from plugin.json via the `mcpServers` field.

```json
{
  "mcpServers": {
    "server-name": {
      "type": "local",
      "command": "uv",
      "args": ["run", "extensions/my-server/server.py"],
      "env": { "API_KEY": "..." },
      "tools": ["*"]
    }
  }
}
```

## Server Types

### Local/STDIO (Recommended)

Starts a local process communicating via standard input/output.

```json
{
  "command": "uv",
  "args": ["run", "extensions/server/server.py"],
  "env": {}
}
```

- `command`: CLI tool or path to executable
- `args`: Command arguments (string array)
- `env`: Environment variables (PATH is auto-inherited)
- STDIO transport recommended for cross-tool compatibility

### Remote HTTP

```json
{
  "type": "http",
  "url": "https://api.example.com/mcp",
  "headers": { "Authorization": "Bearer ..." }
}
```

### Remote SSE (Legacy)

```json
{
  "type": "sse",
  "url": "https://api.example.com/sse"
}
```

## Tool Configuration

The `tools` field specifies available tools:
- `"*"` — include all tools from this server
- `["tool1", "tool2"]` — specific tools only

## Management Commands

- `/mcp show` — list all configured servers
- `/mcp show SERVER-NAME` — show server details
- `/mcp edit SERVER-NAME` — edit configuration
- `/mcp delete SERVER-NAME` — remove server
- `/mcp disable SERVER-NAME` — temporarily disable
- `/mcp enable SERVER-NAME` — re-enable

## Best Practices for Plugin MCP Servers

1. Use STDIO transport (local processes) for reliability
2. Extension servers should live in `extensions/{name}/`
3. Each extension should have a `server.py` entry point and `README.md`
4. Use `uv run` for Python servers (handles dependencies via inline script metadata)
5. Keep servers read-only when possible — minimize write operations
6. Set reasonable timeouts in server implementations
