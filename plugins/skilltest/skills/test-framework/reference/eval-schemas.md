# Eval Schemas for Skill Testing

JSON schemas for the four-layer test framework.

---

## trigger-evals.json

Defines trigger accuracy tests for a skill. Located at `tests/evals/triggers/{name}.json`.

Tests whether a skill's description causes Claude to activate for the right prompts.

```json
{
  "skill_name": "my-skill",
  "evals": [
    {"query": "Run the smoke tests on the staging environment", "should_trigger": true},
    {"query": "Check if my terraform module compiles", "should_trigger": false}
  ]
}
```

**Fields:**
- `skill_name`: Must match the skill's frontmatter `name`
- `evals[].query`: A realistic user prompt (specific, detailed, varied phrasing)
- `evals[].should_trigger`: Whether this skill should activate for this query

### Writing Good Eval Queries

**Should-trigger queries (8-10 per skill):**
- Different phrasings of the same intent (formal, casual, abbreviated)
- Cases where the user doesn't name the skill but clearly needs it
- Edge cases and uncommon use cases
- Cases where this skill competes with another but should win

**Should-NOT-trigger queries (8-10 per skill):**
- Near-misses that share keywords but need a different skill
- Adjacent domains with ambiguous phrasing
- Queries that touch on the skill's domain but in the wrong context

**Bad queries** (too easy, don't test anything):
- `"run tests"` — too generic
- `"write a fibonacci function"` — obviously irrelevant

**Good queries** (realistic, specific, varied):
- `"can you run the API integration tests against staging and tell me if anything regressed since last deploy?"`
- `"what's the pass rate for our smoke tests over the last week?"`

---

## scenario.json

Defines multi-turn session test scenarios. Located at `tests/evals/scenarios/{name}.json`.

```json
{
  "name": "my-skill-workflow",
  "description": "Test my-skill routing and context handling",
  "ready_pattern": "❯|\\$|>",
  "steps": [
    {
      "name": "initial-query",
      "prompt": "what tests are available for the API service?",
      "timeout": 90,
      "pause_after": 3,
      "assertions": [
        {
          "pattern": "test|spec|suite",
          "type": "regex",
          "description": "Identifies available tests"
        },
        {
          "pattern": "deploy|infrastructure",
          "type": "not_contains",
          "description": "Does NOT route to infrastructure domain"
        }
      ]
    }
  ]
}
```

**Fields:**
- `name`: Scenario identifier
- `description`: Human-readable description
- `ready_pattern`: Regex to detect when CLI is ready for input
- `steps[].name`: Step identifier
- `steps[].prompt`: The prompt to send (must be read-only!)
- `steps[].timeout`: Max seconds to wait for response
- `steps[].pause_after`: Seconds to wait between steps
- `steps[].assertions`: List of checks against the response

**Assertion types:**
- `contains`: Case-insensitive substring search
- `regex`: Full regex with IGNORECASE | MULTILINE
- `not_contains`: Pattern must NOT appear in output

---

## benchmark.json

Output from skill value comparison. Located at `tests/benchmarks/`.

```json
{
  "skill_name": "my-skill",
  "scenario": "my-skill-workflow",
  "timestamp": "2026-03-20T10:30:00Z",
  "num_runs": 3,
  "with_skill": [
    {
      "pass_rate": 1.0,
      "total_assertions": 6,
      "passed_assertions": 6,
      "duration": 45.0
    }
  ],
  "without_skill": [
    {
      "pass_rate": 0.5,
      "total_assertions": 6,
      "passed_assertions": 3,
      "duration": 38.0
    }
  ],
  "summary": {
    "with_skill": {"mean_pass_rate": 0.95, "stddev_pass_rate": 0.05, "runs": 3},
    "without_skill": {"mean_pass_rate": 0.40, "stddev_pass_rate": 0.15, "runs": 3},
    "delta_pass_rate": 0.55,
    "verdict": {
      "verdict": "VALUABLE",
      "explanation": "Skill improves pass rate by +55%. Keep it.",
      "action": "keep"
    }
  }
}
```

**Verdicts:**
- `VALUABLE` (delta > +10%): Keep
- `MARGINAL` (+1-10%): Review context cost
- `REDUNDANT` (~0%, both high): Model already knows this
- `INEFFECTIVE` (~0%, both low): Rewrite the skill
- `HARMFUL` (negative): Remove or rewrite
