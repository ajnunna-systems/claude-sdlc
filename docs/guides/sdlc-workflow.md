# SDLC Workflow Guide

The `sdlc` plugin is built around one core idea: **spec first, implement second**. Every code change starts with a markdown specification in `.claude/specs/`. This separation lets you review — and correct — the plan before any code is written.

## The Spec-First Mental Model

```
describe the change
       ↓
/sdlc:feature|bug|chore|tdd  →  .claude/specs/*.md  (the plan)
       ↓
review and edit the spec if needed
       ↓
/sdlc:implement .claude/specs/your-spec.md  (the code)
       ↓
/sdlc:branch → /sdlc:commit → /sdlc:pull_request
```

The spec commands do the research — reading your codebase, analysing patterns, identifying integration points — and write that understanding into a structured markdown file. The implement command then consumes that file as its instructions.

## Choosing the Right Command

The hardest part for new users is picking between `/feature`, `/bug`, and `/chore`. The decision turns on what kind of change you're making:

| Change type | Command | Description |
|-------------|---------|-------------|
| Adding new user-visible behaviour | `/sdlc:feature` | Use this for new capabilities and enhancements to existing features. "New" refers to the functionality being added, not whether the feature area already exists. |
| Fixing broken behaviour | `/sdlc:bug` | Use when something works incorrectly. Optimised for root cause analysis and regression prevention. |
| Internal improvement, no behaviour change | `/sdlc:chore` | Refactoring, dependency updates, performance work, test coverage, documentation. The user experience doesn't change. |
| Strict test-first development | `/sdlc:tdd` | Red-Green-Refactor cycle. Use when you want tests written before any implementation code. |

**The enhancement case:** If you're adding a new option to an existing feature, extending an existing API, or improving what a feature does — that's `/sdlc:feature`, not `/sdlc:chore`. The `/chore` command is for changes that improve the codebase without changing what it does from the user's perspective.

**When in doubt:** ask yourself whether a user would notice the change in a demo. If yes, it's a feature or bug. If no, it's a chore.

## Full Workflow Walkthrough

### 1. Prime (optional but recommended on a new codebase)

```bash
/sdlc:prime
```

Reads your codebase and builds a mental model. Run this once when starting work on an unfamiliar project. Subsequent commands will do their own targeted analysis, but priming helps orient you first.

### 2. Create a Spec

```bash
/sdlc:feature add CSV export to the reports page
/sdlc:bug     login fails when email contains uppercase letters
/sdlc:chore   migrate from moment.js to date-fns
```

Each command launches an Explore agent for deep codebase analysis, then writes a structured spec to `.claude/specs/`. The spec includes:

- Problem statement and solution approach
- Relevant files (existing and new)
- Step-by-step implementation tasks
- Testing strategy and acceptance criteria
- Validation commands

**Read the spec before implementing.** The analysis is thorough but not infallible. If the spec misidentifies integration points or proposes the wrong approach, edit it before proceeding.

### 3. Implement

```bash
/sdlc:implement .claude/specs/feature-csv-export.md
```

Works through the spec tasks one at a time, validating before marking each complete. Runs the project's test suite at the end and checks acceptance criteria.

### 4. Branch and Commit

```bash
/sdlc:branch .claude/specs/feature-csv-export.md
/sdlc:commit .claude/specs/feature-csv-export.md
```

Creates a conventionally named branch from the spec and commits all changes with a message derived from the spec content.

### 5. Pull Request

```bash
/sdlc:pull_request .claude/specs/feature-csv-export.md
```

Opens a PR with a structured description generated from the spec.

### 6. Address Review Comments

```bash
/sdlc:pr_resolve 42
```

Reads all open review comments on PR #42, implements each fix, posts replies to each thread, and resolves them. Runs in parallel across comments.

## Security Gates

The `sdlc` plugin includes security commands you can run at any point in the workflow:

```bash
/sdlc:secure          # SAST-style review of changed files (OWASP Top 10)
/sdlc:audit           # Dependency vulnerability scan
/sdlc:secrets         # Scan for hardcoded credentials and API keys
/sdlc:sbom            # Generate a Software Bill of Materials
/sdlc:license         # Check dependency license compatibility
/sdlc:threat_model    # Generate a STRIDE threat model for a feature
```

A natural checkpoint is after `/sdlc:implement` and before `/sdlc:pull_request`:

```bash
/sdlc:implement .claude/specs/feature-csv-export.md
/sdlc:secure
/sdlc:secrets
/sdlc:pull_request .claude/specs/feature-csv-export.md
```

## Locating Specs

If you lose track of which spec file to pass to a command:

```bash
/sdlc:locate
```

Lists all specs in `.claude/specs/` with their descriptions.

## The Agents

The `sdlc` plugin ships three specialised agents that activate automatically during workflows when relevant:

| Agent | Activates for |
|-------|--------------|
| `architecture-strategist` | Architectural review of code changes, component boundaries, design pattern adherence |
| `performance-oracle` | Algorithmic complexity, query analysis, memory usage, scalability concerns |
| `pr-comment-resolver` | Implementing and replying to PR review comments |

You don't invoke these directly — they're available as subagent types that commands delegate to when appropriate. If you've run `/cadre:init`, your project-specific agents are also available in the same way.
