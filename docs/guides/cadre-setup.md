# Cadre Setup Guide

`cadre` bootstraps a multi-agent development team tailored to your specific codebase. Instead of using generic agents, you end up with agents that have named ownership of specific parts of your project.

## What Cadre Produces

Running `/cadre:init` generates these files in your project:

```
.claude/
├── agents/
│   ├── api-dev.md          # Owns src/api/ — won't touch frontend
│   ├── frontend-dev.md     # Owns src/client/ — won't touch API
│   └── shared-libs.md      # Owns packages/shared/
├── skills/cadre/SKILL.md   # Local /cadre coordinator skill
└── cadre/
    ├── config.yaml         # Team configuration and routing rules
    ├── routing.md          # Human-readable routing reference
    └── decisions.md        # Shared decisions log
docs/
├── architecture.md         # System architecture overview
└── decisions/              # ADR templates and index
```

The `.claude/agents/*.md` files are standard Claude Code subagent definitions — each agent knows what it owns, what it must not touch, and how to work within its boundaries. These are used automatically by `sdlc` commands when they delegate work.

## How the Init Process Works

`/cadre:init` follows four steps:

**Step 1 — Project analysis.** Runs a script to detect languages, frameworks, and project structure, then launches an Explore agent to understand module boundaries, entry points, and ownership boundaries.

**Step 2 — Team debate.** Two agents are spawned simultaneously via [Claude Code's agent teams feature](https://code.claude.com/docs/en/agent-teams):
- `cadre-proposer` designs the team composition and routing rules
- `cadre-critic` reviews the proposal for coverage gaps, redundant agents, and routing holes
- They iterate (up to 3 rounds) until the critic sends `AGREED`

This adversarial process catches issues a single-pass analysis would miss — agents with overlapping ownership, parts of the codebase nobody owns, or routing rules that can't distinguish between request types.

**Step 3 — Generation.** The debate result (a JSON proposal) is fed into generation scripts that produce all the files listed above.

**Step 4 — Validation.** A doctor script checks that every generated file is structurally valid and that every code path has exactly one owning agent.

## Agent Teams Requirement

The debate step requires `TeamCreate` and `SendMessage` — tools from Claude Code's agent teams feature. If your Claude Code subscription or environment doesn't include agent teams, the debate step will fail with an error about those tools being unavailable.

**What still works without agent teams:** The init orchestrator can still analyse your project and generate a team design unilaterally — it just skips the adversarial review. Your `.claude/agents/*.md` files will be created, but the team composition won't have been stress-tested by the critic agent.

If you see a `TeamCreate`/`SendMessage` error but your agent files were still created, that's exactly what happened. Your team is functional; it just didn't go through the debate. Check `.claude/cadre/routing.md` to verify coverage manually (every directory should map to exactly one agent with no gaps or overlaps).

## Validating Your Team

After init completes, check the generated routing:

```bash
cat .claude/cadre/routing.md
```

Look for:
- **No orphaned paths** — every significant directory has an owner
- **No overlapping ownership** — two agents don't claim the same paths
- **Reachable agents** — every agent has at least one routing rule that can trigger it

If the debate ran successfully, the critic will have already checked these. If you got the agent teams error, check these manually.

## Reinitialising

If your project structure changes significantly (new packages, major refactor, adding a backend to a frontend-only project):

```bash
/cadre:init reinit
```

This starts fresh, re-analyses the codebase, and regenerates all agent files.

## How Cadre Relates to SDLC

Cadre and sdlc are complementary. Cadre is a one-time (or periodic) setup step; sdlc is the daily workflow.

```
/cadre:init   →   .claude/agents/*.md
                         ↓
              sdlc commands use these agents
              automatically during analysis
              and implementation phases
```

You don't need cadre for sdlc to work. The sdlc plugin ships its own three generic agents (`architecture-strategist`, `performance-oracle`, `pr-comment-resolver`). Cadre adds project-specific agents on top of those — agents that understand your particular architecture and own specific parts of your codebase.
