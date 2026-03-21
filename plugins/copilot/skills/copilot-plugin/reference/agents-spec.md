# Copilot CLI Agent Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli

## File Format

Agent files use the `.agent.md` extension and live in the agents directory
declared in plugin.json.

```
agents/
├── my-agent.agent.md
└── another-agent.agent.md
```

## Agent File Structure

```markdown
---
name: my-agent
description: "What this agent does and when to use it."
tools:
  - Bash
  - Read
  - Write
---

Markdown body with agent identity, scope, instructions, and capabilities.
```

### Frontmatter Fields

| Field | Required | Rules |
|-------|----------|-------|
| name | Yes | Lowercase letters and hyphens (for programmatic use) |
| description | Yes | Expertise and intended use cases |
| tools | No | List of allowed tools. Default: all tools available |

### Naming Convention

- **Name**: lowercase letters and hyphens only (e.g., `qa-runner`, `cimpl`)
- **Filename**: must be `{name}.agent.md` (must match frontmatter name)

## Tool Access

By default, custom agents have access to all tools. If you restrict access,
add a `tools` list to the frontmatter. Only the listed tools will be available.

## Invocation Methods

1. **Slash command**: `/agent` in interactive mode to select an agent
2. **Explicit instruction**: Name the agent in your prompt
3. **Inference-based**: Copilot auto-selects based on prompt context
4. **Programmatic**: `copilot --agent my-agent --prompt "task"`

## Instructions File (AGENTS.md)

The `AGENTS.md` file at the repository root provides primary instructions.
These have higher influence than additional instructions found elsewhere.

AGENTS.md should contain:
- Identity and voice guidelines
- Work routing table (which agent handles what)
- Delegation rules
- Skill assignments per agent

## Agent vs Skill

| Aspect | Agent | Skill |
|--------|-------|-------|
| Purpose | Specialized persona with scope | Task-specific instructions |
| Activation | Named, routed to, or auto-selected | Slash command or auto-detected |
| Context | Gets its own context window (subagent) | Loaded into current context |
| Persistence | Runs as subagent, isolated | Injected alongside other instructions |
| Tools | Can restrict tool access | No tool restrictions |

## Best Practices

1. Define clear **scope boundaries** — what the agent does AND does not do
2. Keep agents **focused** — one domain per agent
3. Use the **routing table** in AGENTS.md to prevent ambiguity
4. Agents should **not invoke each other** — delegation is one-way from default context
5. Name sub-agents with their parent relationship (e.g., qa-runner under @osdu)
