# Copilot Customization Comparison Matrix

## Overview Table

| Feature | Custom Instructions | Path-specific | Custom Agents | Prompt Files | Skills |
|---------|---------------------|---------------|---------------|--------------|--------|
| **Location** | `.github/copilot-instructions.md` | `.github/instructions/*.instructions.md` | `.github/agents/*.agent.md` | `.github/prompts/*.prompt.md` | `.github/skills/*/SKILL.md` |
| **Scope** | Repository-wide | File pattern | Invoked explicitly | Invoked explicitly | Contextual/explicit |
| **Frontmatter** | None | Required (`applyTo`) | Required | Optional | Required |
| **Auto-applies** | Always | When file matches | No | No | Contextually |
| **Tools config** | No | No (`excludeAgent` only) | Yes | Yes | No |
| **Variables** | No | No | No | Yes | No |
| **Resources** | No | No | No | No | Yes (scripts, examples) |
| **Personal storage** | No | No | `~/.copilot/agents/` | Profile | `~/.copilot/skills/` |

## Detailed Comparison

### When Files Are Loaded

| Type | Loading Behavior |
|------|------------------|
| **Custom Instructions** | Always included in every Copilot interaction for the repository |
| **Path-specific** | Included when working with files matching the glob pattern |
| **Custom Agents** | Only when explicitly invoked via `/agent` or `--agent` flag |
| **Prompt Files** | Only when explicitly invoked via `/prompt-name` |
| **Skills** | Auto-selected based on prompt relevance and skill description |

### Storage Locations

#### Project-Level (Shared with Team)

```
.github/
├── copilot-instructions.md    # Repository-wide instructions
├── instructions/              # Path-specific instructions
│   ├── typescript.instructions.md
│   └── python.instructions.md
├── agents/                    # Custom agents
│   ├── security-reviewer.agent.md
│   └── docs-writer.agent.md
├── prompts/                   # Prompt files
│   ├── code-review.prompt.md
│   └── generate-tests.prompt.md
└── skills/                    # Skills
    └── api-generator/
        └── SKILL.md
```

#### Personal (User-Specific)

```
~/.copilot/
├── agents/                    # Personal agents
│   └── my-agent.agent.md
└── skills/                    # Personal skills
    └── my-skill/
        └── SKILL.md
```

VS Code user prompts are stored in the VS Code profile.

### Tool Access

| Type | Tool Configuration | Default Tools |
|------|-------------------|---------------|
| **Custom Instructions** | None | N/A (instructions only) |
| **Path-specific** | `excludeAgent` only | N/A |
| **Custom Agents** | `tools: ['read', 'search', 'edit']` | All available |
| **Prompt Files** | `tools: ['tool1', 'tool2']` | Inherits from agent |
| **Skills** | N/A | All available when loaded |

### Available Agent Tools

| Tool | Description |
|------|-------------|
| `read` | Read file contents |
| `search` | Search codebase |
| `edit` | Modify files |
| `fetch` | Fetch web content |
| `<mcp-server>/*` | All tools from MCP server |

## Use Case Matrix

| Scenario | Best Choice | Why |
|----------|-------------|-----|
| Enforce coding standards across repo | Custom Instructions | Always active, no user action needed |
| Different rules for frontend/backend | Path-specific Instructions | Glob patterns match directories |
| Security-focused code review | Custom Agent | Specialized persona, limited tools |
| Generate boilerplate with user input | Prompt File | Variables for dynamic content |
| Complex multi-step workflow | Skill | Resources, scripts, detailed guidance |
| Team-wide conventions | Custom Instructions + Agents | Instructions for defaults, agents for tasks |
| Personal productivity shortcuts | Personal Prompts/Agents | Not shared with repo |

## Combining Customizations

Customizations can be layered for powerful effects:

### Example: Full Stack Project

```
.github/
├── copilot-instructions.md              # General coding standards
├── instructions/
│   ├── frontend.instructions.md         # applyTo: "src/frontend/**"
│   └── backend.instructions.md          # applyTo: "src/backend/**"
├── agents/
│   ├── frontend-dev.agent.md            # React/TypeScript expert
│   ├── backend-dev.agent.md             # Node.js/Express expert
│   └── reviewer.agent.md                # Code review specialist
└── prompts/
    ├── new-component.prompt.md          # Generate React component
    └── new-endpoint.prompt.md           # Generate API endpoint
```

### Priority and Conflicts

When multiple customizations apply:

1. **Prompt files** have highest tool priority
2. **Agent tools** used if prompt doesn't specify
3. **Instructions merge** without guaranteed order
4. **Avoid conflicts** by keeping instructions complementary

## Migration Guide

### From AGENTS.md to Custom Agents

**Before (AGENTS.md):**
```markdown
# Agent Instructions
Be a helpful coding assistant...
```

**After (.github/agents/helper.agent.md):**
```yaml
---
name: helper
description: Helpful coding assistant
tools: ['read', 'search', 'edit']
---
# Helper Agent
Be a helpful coding assistant...
```

### From Inline Prompts to Prompt Files

**Before (manual typing):**
```
Review this code for security issues, focusing on input validation...
```

**After (.github/prompts/security-review.prompt.md):**
```yaml
---
name: security-review
description: Review code for security vulnerabilities
agent: ask
---
Review ${file} for security issues, focusing on:
- Input validation
- Authentication
- Authorization
${input:focus:Additional focus areas?}
```
