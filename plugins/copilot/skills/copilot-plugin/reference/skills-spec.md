# Copilot CLI Skill Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-skills

## File Structure

Skills live in subdirectories under the skills path declared in plugin.json.
Each skill directory MUST contain a `SKILL.md` file.

```
skills/
└── my-skill/
    ├── SKILL.md          # Required — skill definition
    ├── scripts/          # Optional — executable scripts
    ├── reference/        # Optional — reference documentation
    ├── templates/        # Optional — output templates
    └── examples/         # Optional — usage examples
```

## SKILL.md Format

### Frontmatter (YAML, Required)

```yaml
---
name: my-skill
description: What this skill does and when Copilot should use it.
---
```

**Only three fields are recognized by the Copilot CLI plugin system:**

| Field | Required | Rules |
|-------|----------|-------|
| name | Yes | Lowercase, hyphens for spaces, typically matches directory name |
| description | Yes | What it does AND when to use it — this is the auto-selection trigger |
| license | No | License information |

**Do NOT include** fields like `allowed-tools`, `metadata`, `argument-hint`, or
`compatibility` in the frontmatter. These are Claude Code fields, not Copilot CLI
fields. Unknown fields may be silently ignored or cause issues.

### Body (Markdown)

The body contains instructions, examples, and guidelines for Copilot to follow
when the skill is active.

## Naming Conventions

- **Skill name**: lowercase, alphanumeric with hyphens, max 64 chars
- **Directory name**: must match the skill name exactly
- **File**: must be named exactly `SKILL.md` (case-sensitive)
- Subdirectory names should be lowercase with hyphens

## Activation

Skills activate in two ways:

1. **Explicit**: User types `/skill-name` as a slash command
2. **Automatic**: Copilot selects the skill based on prompt context and the
   skill's `description` field

The description is the trigger. Write it to include:
- WHAT the skill does
- WHEN it should be used (trigger phrases, contexts)
- WHEN it should NOT be used (to reduce false positives)

## Description Best Practices

**Good description** (specific, mentions triggers):
```
CI/CD test reliability analysis for OSDU platform projects. Detects flaky tests,
calculates pass rates, and provides cloud provider metrics. Use when analyzing
test health, pass rates, flaky tests, test reliability, CI quality, or pipeline
test results. Not for open MRs (use osdu-activity) or contributors (use
osdu-engagement).
```

**Bad description** (vague, no triggers):
```
Helps with testing stuff.
```

## Skill vs Custom Instructions

Use **custom instructions** for simple rules relevant to almost every task.
Use **skills** for detailed instructions that Copilot should only access when relevant.

## Management Commands

- `/skills list` — list all available skills
- `/skills` — enable/disable specific skills
- `/skills info` — detailed information
- `/skills reload` — refresh during sessions
