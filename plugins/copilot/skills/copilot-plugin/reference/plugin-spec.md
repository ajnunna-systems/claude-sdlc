# Copilot CLI Plugin Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-creating

## plugin.json Manifest (Required)

The root-level manifest file. Minimum required fields:

```json
{
  "name": "plugin-name",
  "description": "What this plugin does",
  "version": "1.0.0",
  "author": { "name": "Name", "email": "email" },
  "license": "MIT",
  "keywords": ["tag1", "tag2"],
  "agents": "agents/",
  "skills": "skills/",
  "hooks": "hooks.json",
  "mcpServers": ".mcp.json"
}
```

| Field | Required | Type | Notes |
|-------|----------|------|-------|
| name | Yes | string | Plugin identifier for install/uninstall |
| description | Yes | string | Brief explanation |
| version | Yes | string | Semver (X.Y.Z) |
| author | No | object | `name` and `email` properties |
| license | No | string | SPDX identifier |
| keywords | No | string[] | Searchable tags |
| agents | No | string | Path to agents directory |
| skills | No | string/string[] | Path(s) to skill directories |
| hooks | No | string | Path to hooks.json |
| mcpServers | No | string | Path to .mcp.json |

## Plugin Installation & Cache

- Install: `copilot plugin install ./path-to-plugin`
- Components are cached on install. **Must reinstall after local modifications.**
- Uninstall: `copilot plugin uninstall NAME` (uses `name` field, not path)
- Verify: `copilot plugin list`, `/plugin list`, `/agent`, `/skills list`

## Directory Structure

```
my-plugin/
├── plugin.json          # Required manifest
├── AGENTS.md            # Primary instructions (highest influence)
├── agents/              # Custom agent definitions
│   └── *.agent.md
├── skills/              # Skill implementations
│   └── skill-name/
│       └── SKILL.md
├── hooks.json           # Hook configurations
├── .mcp.json            # MCP server configurations
└── extensions/          # MCP server implementations
```
