# Frequently Asked Questions

## General

### What's the difference between sdlc and cadre?

They serve different phases of work.

`sdlc` is your day-to-day development workflow: spec → implement → test → PR. You use it constantly.

`cadre` is a one-time (or periodic) team setup: it analyses your codebase and generates specialised agent definitions tailored to your project structure. Once set up, those agents are used automatically by `sdlc` commands.

You can use `sdlc` without ever running `cadre`. The sdlc plugin ships its own three generic agents (`architecture-strategist`, `performance-oracle`, `pr-comment-resolver`) that work for any project. Cadre adds project-specific agents on top of those.

### Do I need to install all four plugins?

No. Each plugin is independent. Most people should start with `sdlc`. Add `cadre` when you want project-specific agents. Add `skilltest` if you're building or maintaining plugins. Add `copilot` if you're building GitHub Copilot CLI plugins.

---

## SDLC Workflow

### What's the right command for modifying an existing feature?

It depends on the nature of the change, not whether the feature already exists:

| You're doing this | Use this command |
|---|---|
| Adding new user-visible behaviour to an existing feature | `/sdlc:feature` |
| Fixing broken behaviour | `/sdlc:bug` |
| Refactoring, improving internals, no behaviour change | `/sdlc:chore` |

The "new" in `/sdlc:feature` refers to the functionality being added, not whether the feature area exists. If you're extending what a feature does — adding an option, supporting a new case, improving what it returns — that's `/sdlc:feature`.

The decision test: would a user notice this change in a demo? If yes, it's a feature or bug. If no, it's a chore.

### Why do I need to create a spec before implementing? Can I just ask Claude to make the change directly?

You can, but the spec step is what makes the workflow reliable at scale. The spec commands do the deep codebase analysis — running Explore agents, identifying integration points, checking for similar patterns — and commit that understanding to a file you can review. The implement command then follows that file precisely.

Skipping the spec means Claude is analysing and implementing in a single pass with no checkpoint. The spec-first approach lets you catch bad assumptions before any code is written.

### The spec looks wrong. Should I edit it before implementing?

Yes. The spec is an input to `/sdlc:implement`, not a sacred document. If the analysis misidentified an integration point, proposed the wrong approach, or missed a dependency — edit the spec first. That's the whole point of the separation.

### What happens to the spec files after implementation?

They live in `.claude/specs/` indefinitely. They serve as a record of what was planned and why. The `implement` command updates them with completed acceptance criteria and notes any deviations from the original plan.

### Can I run security commands on just the changed files?

Yes. `/sdlc:secure` analyses the currently changed files (git diff) rather than the whole codebase. Run it after implementing and before opening a PR.

---

## Cadre

### I got a TeamCreate / SendMessage error during cadre:init. Did it break?

Not entirely. That error means the debate step couldn't run — the two agents (`cadre-proposer` and `cadre-critic`) couldn't be spawned simultaneously to argue about the team design. This requires [Claude Code's agent teams feature](https://code.claude.com/docs/en/agent-teams).

If your `.claude/agents/*.md` files were still created, it means the orchestrator fell back to a single-pass analysis and generated the team without the adversarial review. Your team is functional — it just wasn't stress-tested for coverage gaps and routing collisions.

Check `.claude/cadre/routing.md` manually to verify:
- Every significant directory has an owning agent
- No two agents claim the same paths
- Every agent is reachable by at least one routing rule

### Do I need agent teams enabled to use cadre at all?

The `cadre:init` process works partially without agent teams — you'll get agents generated, but without the debate quality check. The agents themselves, once generated, work without agent teams. They're just standard Claude Code subagent definitions (`.claude/agents/*.md`) that any `sdlc` command can use.

### How do I know if my cadre team is well-designed?

Read `.claude/cadre/routing.md` after init. A well-designed team has:

1. **Complete coverage** — every source directory maps to exactly one agent
2. **Symmetric boundaries** — if agent A owns `src/api/`, agent B's instructions say not to touch `src/api/`
3. **Distinct routing** — you can look at any user request and know which agent should handle it without ambiguity
4. **A catch-all rule** — cross-cutting work (features that span multiple owned directories) routes to a "team" mode that involves all agents

If the debate ran, the critic will have checked all of this. If it didn't run, check these manually.

### When should I reinitialise my cadre team?

When your project structure changes significantly: you've added a new package or service, done a major architectural refactor, or split a monolith into multiple components. Run:

```bash
/cadre:init reinit
```

---

## Skilltest

### Is skilltest only useful if I'm building plugins?

Primarily, yes — it's a framework for validating Claude Code plugin skills, agents, and commands. If you're using plugins but not building them, you don't need skilltest.

If you're building any plugin for this marketplace, skilltest is how you verify quality before distribution. See [skilltest-guide.md](skilltest-guide.md) for a full walkthrough.

### What's the difference between L2 trigger evals and unit tests?

Unit tests (pytest) test deterministic code — scripts, validators, Python utilities. L2 trigger evals test probabilistic routing — whether Claude activates your skill for the right prompts. They're answering different questions and neither substitutes for the other.

### My skill gets REDUNDANT on L4. Is that bad?

It means the model handles the task at high quality both with and without the skill loaded. That's not a catastrophic failure, but it means you're paying a context window cost for no improvement. Every skill loaded into a conversation consumes tokens. A REDUNDANT skill is overhead with no return.

The right response is to either remove the skill or investigate whether it was providing value for a different set of prompts than your scenario covers. Re-run L4 with a different scenario before removing it.

### How often should I run L4?

Quarterly is a reasonable cadence for stable skills. Also run it:
- After significantly rewriting a skill's instructions
- After a Claude model upgrade
- Before adding a new skill (to establish a baseline)

L4 makes live API calls and takes 5+ minutes per skill — it's a periodic audit, not a CI gate.
