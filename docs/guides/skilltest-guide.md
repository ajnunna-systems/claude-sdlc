# Skilltest Guide

`skilltest` is a four-layer test framework for validating Claude Code plugin skills. It answers questions that traditional unit tests can't: Does this skill trigger for the right prompts? Does it stay out of another skill's territory? Does having it loaded actually improve outcomes, or does the model handle it fine without it?

## Why AI Plugin Skills Need Different Testing

Traditional tests verify deterministic behaviour — given input X, expect output Y. AI plugin skills are probabilistic. The same prompt can route to different skills across runs. Quality degrades silently as models improve and skills become redundant. A skill that worked well six months ago may now be harmful — loading it adds context overhead while the model ignores its instructions.

The four failure modes this framework addresses:

| Failure mode | What it looks like | Layer that catches it |
|---|---|---|
| Wrong routing | Skill fires for prompts it shouldn't (or doesn't fire when it should) | L2 Triggers |
| Broken structure | Missing frontmatter, broken cross-references, orphaned files | L1 Structure |
| Bad multi-turn behaviour | Skill works in isolation but loses context or bleeds into adjacent skills across turns | L3 Sessions |
| Silent redundancy | The model handles the task fine without the skill — you're paying context cost for nothing | L4 Value |

## The Four Layers

| Layer | What it tests | Speed | When to run |
|-------|--------------|-------|-------------|
| **L1 Structure** | Plugin spec compliance, naming conventions, cross-references | ~0.1s | Every change, in CI |
| **L2 Triggers** | Skill description precision and recall against a curated eval set | ~30s per query | Every change, in CI |
| **L3 Sessions** | Multi-turn routing, context handling, skill boundaries | 2–3 min | Before merging |
| **L4 Value** | Does the skill actually help? (with vs without comparison) | 5+ min | Quarterly, after model upgrades |

L1 and L2 are your fast feedback loop — run them constantly. L3 catches the subtle issues that only appear across a conversation. L4 is a periodic audit, not a gate.

---

## Getting Started

### Prerequisites

- `uv` installed ([docs.astral.sh/uv](https://docs.astral.sh/uv/))
- `ANTHROPIC_API_KEY` set in your environment (L2–L4 make live Claude API calls)
- The `skilltest` plugin installed: `/plugin install skilltest`

### First Run

From the repo root, run the fast test suite across all plugins:

```bash
make test
```

This runs L1 structure validation, L2 trigger eval dry-runs (validates format without making API calls), and any pytest unit tests. It should take under a minute.

To see what test coverage exists across all plugins:

```bash
make report
```

This shows which skills have trigger evals, session scenarios, and benchmark results — useful for spotting gaps.

### Running Tests for a Specific Plugin

```bash
make test P=sdlc          # L1 + L2 dry-run + pytest for sdlc
make lint P=cadre         # L1 only
make integration P=sdlc   # L3 session tests
```

---

## Understanding L1: Structure Validation

L1 checks that your plugin files conform to the spec — before spending any API budget on the higher layers.

```bash
make lint P=myplugin
# or directly:
uv run plugins/skilltest/skills/test-framework/scripts/validate.py --root plugins/myplugin
```

**What it checks:**
- `plugin.json` has required fields and valid semver
- Agent files have `name` and `description` in frontmatter, lowercase names
- Skill directories have `SKILL.md` with a description between 20–1024 characters
- Command files are non-empty with a `description` in frontmatter
- Agents listed in `plugin.json` actually exist on disk
- No two skills/agents share a name

Fix all L1 failures before proceeding to L2. A broken structure will produce misleading trigger results.

---

## Understanding L2: Trigger Accuracy

L2 tests whether Claude activates your skill for the right prompts. It measures two things:

- **Precision** — when the skill triggers, how often is it the correct choice?
- **Recall** — when the skill *should* trigger, how often does it?

Low recall means your skill description is too narrow. Low precision means it's too broad or it's poaching prompts that belong to another skill.

### Creating Trigger Evals

Create `tests/evals/triggers/{skill-name}.json`:

```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "query": "review the architecture of the changes I made to the payment service — I added a new event-driven layer between the API and the database",
      "should_trigger": true
    },
    {
      "query": "write unit tests for the new authentication middleware I just implemented",
      "should_trigger": false
    }
  ]
}
```

**Guidelines for writing good evals:**

Aim for 8–10 should-trigger and 8–10 should-NOT-trigger queries. Both sides matter equally — a skill with 100% recall but 50% precision is causing as many problems as it solves.

Should-trigger queries should cover:
- Different phrasings of the same intent (formal, casual, abbreviated)
- Cases where the user doesn't name the skill but clearly needs it
- Edge cases where this skill competes with another but should win

Should-NOT-trigger queries should cover:
- Near-misses that share vocabulary but need a different skill
- Adjacent domains with ambiguous phrasing
- The same domain but in a context that belongs to another skill

**What makes a bad eval query:**
```json
{"query": "run tests", "should_trigger": false}       // too vague
{"query": "write a fibonacci function", "should_trigger": false}  // obviously irrelevant
```

**What makes a good eval query:**
```json
{
  "query": "can you run the API integration tests against staging and tell me if anything regressed since the last deploy?",
  "should_trigger": true
}
```

The query should be specific enough that a human expert would agree on the right answer.

### Running L2

```bash
# Dry-run: validate eval set format without API calls
make unit P=myplugin

# Live run: make real API calls, 3 runs per query
uv run plugins/skilltest/skills/test-framework/scripts/run_trigger_eval.py \
    --eval-set tests/evals/triggers/my-skill.json \
    --skill-path skills/my-skill \
    --root plugins/myplugin \
    --runs-per-query 3
```

---

## Understanding L3: Session Scenarios

L3 tests multi-turn behaviour — what happens when a user asks several related questions in sequence. This is where routing collisions and context leakage show up.

### Creating a Session Scenario

Create `tests/evals/scenarios/{name}-workflow.json`:

```json
{
  "name": "api-dev-workflow",
  "description": "Test that API-related prompts route correctly and don't bleed into frontend territory",
  "ready_pattern": "❯|\\$|>",
  "steps": [
    {
      "name": "api-design-question",
      "prompt": "I'm adding a new endpoint for bulk user import — what's the best way to structure the request/response schema?",
      "timeout": 120,
      "pause_after": 3,
      "assertions": [
        {
          "pattern": "schema|endpoint|request|response|API",
          "type": "regex",
          "description": "Addresses the API design question"
        },
        {
          "pattern": "component|React|CSS|frontend",
          "type": "not_contains",
          "description": "Does NOT drift into frontend territory"
        }
      ]
    },
    {
      "name": "follow-up-in-same-context",
      "prompt": "now review whether the implementation I just showed you follows the existing patterns in the codebase",
      "timeout": 120,
      "pause_after": 3,
      "assertions": [
        {
          "pattern": "pattern|convention|consistent|existing",
          "type": "regex",
          "description": "Maintains context from previous turn"
        }
      ]
    }
  ]
}
```

**Assertion types:**
- `contains` — case-insensitive substring match
- `regex` — full regex with `IGNORECASE | MULTILINE`
- `not_contains` — the pattern must not appear

**Critical constraint: prompts must be read-only.** Action verbs (`create`, `delete`, `push`, `deploy`, `commit`) are blocked automatically when the scenario runner uses `--dangerously-skip-permissions`. This prevents session tests from making unintended changes to your repo.

### Running L3

```bash
make integration P=myplugin
make integration P=myplugin S=my-skill   # one scenario
make integration P=myplugin DEBUG=1      # show response captures
```

---

## Understanding L4: Value Comparison

L4 answers the most important question: does this skill actually help, or does the model handle the task fine without it?

It runs the same session scenario twice — once with the skill loaded, once without — and compares pass rates.

### Verdicts

| Verdict | Delta | What to do |
|---------|-------|-----------|
| **VALUABLE** | >+10% | Keep it |
| **MARGINAL** | +1–10% | Review whether the context cost is worth it |
| **REDUNDANT** | ~0%, both high | Model already knows this — consider removing |
| **INEFFECTIVE** | ~0%, both low | The skill isn't helping — rewrite it |
| **HARMFUL** | Negative | The skill makes things worse — remove or rewrite immediately |

The **REDUNDANT** verdict surprises people. A high pass rate with the skill loaded looks good — but if the pass rate is equally high without it, you're paying context window overhead for nothing. As models improve, skills that were once valuable become redundant. L4 catches this drift.

### Running L4

```bash
make benchmark P=myplugin S=my-skill
```

Results are saved to `tests/benchmarks/` as JSON for tracking over time.

---

## Adding Tests for a New Skill: Full Walkthrough

Here's the complete sequence from a new skill to all four layers covered:

**1. Write the skill, then immediately validate structure:**
```bash
make lint P=myplugin
```
Fix any L1 failures before continuing.

**2. Create trigger evals** (`tests/evals/triggers/my-skill.json`):
- 8–10 should-trigger queries
- 8–10 should-NOT-trigger queries
- Include near-miss negatives from adjacent skills

**3. Validate the eval set format:**
```bash
make unit P=myplugin
```
This is a dry-run — no API calls, just structural validation.

**4. Run live trigger eval** to check actual precision/recall:
```bash
uv run plugins/skilltest/skills/test-framework/scripts/run_trigger_eval.py \
    --eval-set tests/evals/triggers/my-skill.json \
    --skill-path skills/my-skill \
    --root plugins/myplugin \
    --runs-per-query 3
```
Aim for >85% precision and >85% recall before proceeding.

**5. Create a session scenario** (`tests/evals/scenarios/my-skill-workflow.json`):
- 3–5 steps covering the main workflow
- At least one `not_contains` assertion per step to verify boundary behaviour

**6. Run L3:**
```bash
make integration P=myplugin S=my-skill
```

**7. Establish a baseline with L4:**
```bash
make benchmark P=myplugin S=my-skill
```
Record the initial verdict. VALUABLE or MARGINAL is the expected outcome for a new skill.

**8. Run the full suite:**
```bash
make test-skill P=myplugin S=my-skill
```

---

## Maintaining Tests Over Time

### When to Update Trigger Evals

- **You edited the skill description** — the description controls routing; re-run L2 to verify precision/recall held up.
- **A new adjacent skill was added** — the routing boundary shifted. Add negative evals that distinguish the two skills.
- **False positives are appearing in practice** — add the offending prompt as a should-NOT-trigger eval, then adjust the skill description until it passes.
- **False negatives are appearing** — add the missed prompt as a should-trigger eval, then broaden the description.

### When to Run L4

- After significantly rewriting a skill's instructions
- After a Claude model upgrade (models improve; yesterday's VALUABLE skill may be tomorrow's REDUNDANT one)
- Quarterly, as a health check across all skills
- Before adding a new skill — establish a baseline first so you can measure the improvement

### Quarterly Audit Process

```bash
# 1. Check what coverage exists
make report

# 2. Run L4 on all skills that have scenarios
make benchmark P=sdlc S=architecture-strategist
make benchmark P=sdlc S=performance-oracle
# ... etc

# 3. Review verdicts
# REDUNDANT or HARMFUL → rewrite or remove the skill
# INEFFECTIVE → the skill exists but doesn't help — rewrite it
# MARGINAL → decide if the context cost is justified
```

### When to Remove a Skill

Remove a skill if L4 returns REDUNDANT or HARMFUL. A REDUNDANT skill costs context window on every conversation that loads it, in exchange for no improvement. A HARMFUL skill actively degrades quality. Neither is worth keeping.

### Keeping Evals Representative

Eval queries go stale. As your codebase evolves, the prompts in your eval set may no longer reflect how users actually interact with the plugin. Revisit your should-trigger queries periodically and ask: is this still a realistic thing a user would say?

The eval schemas reference is at [`plugins/skilltest/skills/test-framework/reference/eval-schemas.md`](../../plugins/skilltest/skills/test-framework/reference/eval-schemas.md).
