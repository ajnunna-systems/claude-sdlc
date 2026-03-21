# Copilot CLI Custom Instructions Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions

## Instruction File Types

### 1. AGENTS.md (Primary Instructions)

- **Location**: Repository root directory
- **Influence**: Highest — "primary instructions" have more effect on responses
- **Format**: Plain markdown, no frontmatter required
- **Purpose**: Identity, voice, routing, delegation rules

Also recognized at root: `CLAUDE.md` (Claude-specific), `GEMINI.md` (Gemini-specific)

### 2. Repository-Wide Instructions

- **Location**: `.github/copilot-instructions.md`
- **Influence**: Applied to all requests in the repository
- **Format**: Plain markdown, no frontmatter
- **Purpose**: Coding standards, project conventions

### 3. Path-Specific Instructions

- **Location**: `.github/instructions/*.instructions.md`
- **Format**: Requires YAML frontmatter with `applyTo` glob pattern
- **Purpose**: File-type-specific rules

```yaml
---
applyTo: "**/*.ts,**/*.tsx"
---
Use functional components with hooks. Prefer interfaces over types.
```

Optional field: `excludeAgent` — restricts to `"code-review"` or `"coding-agent"`

### 4. Local Instructions (Personal)

- **Location**: `$HOME/.copilot/copilot-instructions.md`
- **Influence**: Applied within specific local environments only

## Key Rules

1. Instructions use natural language in Markdown format
2. Whitespace between instructions is ignored
3. Changes become available immediately after saving (in active session)
4. When both path-specific and repository-wide exist, both are used
5. Primary instructions (AGENTS.md at root) have the strongest influence

## For This Plugin

This plugin uses:
- `AGENTS.md` at root — identity, voice, work routing, skill assignments
- No `.github/copilot-instructions.md` — not needed since AGENTS.md covers it
- No path-specific instructions — not applicable to a plugin
- No CLAUDE.md — this is a Copilot plugin, not a Claude Code project

**Important**: `SOUL.md` and `routing.md` are NOT recognized instruction formats.
Always use `AGENTS.md` for primary instructions in Copilot CLI plugins.
