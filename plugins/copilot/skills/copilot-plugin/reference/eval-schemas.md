# Eval Schemas for Copilot CLI Plugin Testing

Adapted from the official skill-creator plugin's evaluation framework for use
with Copilot CLI plugins.

---

## trigger-evals.json

Defines trigger accuracy tests for a skill. Located at `tests/evals/triggers/{name}.json`.

Tests whether a skill's description causes Copilot to activate for the right prompts.

```json
{
  "skill_name": "osdu-qa",
  "evals": [
    {"query": "Run the smoke tests on azure/ship", "should_trigger": true},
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
- `"hey can you run the legal and storage API tests against our cimpl/qa environment? I want to see if the latest deploy broke anything"`
- `"what's the pass rate for the smoke tests on azure/ship over the last week?"`

---

## evals.json

Defines functional test cases for a skill. Located at `skills/{name}/evals/evals.json`.

```json
{
  "skill_name": "osdu-qa",
  "evals": [
    {
      "id": 1,
      "prompt": "Run the smoke tests on the current environment",
      "expected_output": "Test execution summary with pass/fail counts",
      "files": [],
      "expectations": [
        "Health check is performed before test execution",
        "Results include pass rate as a percentage",
        "Failed tests are listed with error details"
      ]
    }
  ]
}
```

**Fields:**
- `skill_name`: Must match the skill's frontmatter `name`
- `evals[].id`: Unique integer identifier
- `evals[].prompt`: The task to execute
- `evals[].expected_output`: Human-readable description of what success looks like
- `evals[].files`: Optional input files (relative to skill root)
- `evals[].expectations`: Verifiable assertions about the output

---

## grading.json

Output from grading an eval run. Located at `<run-dir>/grading.json`.

```json
{
  "expectations": [
    {
      "text": "Health check is performed before test execution",
      "passed": true,
      "evidence": "Transcript shows 'Checking azure/ship health... OK (245ms)' before test run"
    }
  ],
  "summary": {
    "passed": 2,
    "failed": 1,
    "total": 3,
    "pass_rate": 0.67
  }
}
```

**Grading rules:**
- PASS: Clear evidence the expectation is true AND reflects genuine task completion
- FAIL: No evidence, contradicted, superficial compliance, or unverifiable
- Use exact fields: `text`, `passed`, `evidence` (viewer depends on these)

---

## benchmark.json

Aggregated results comparing with-skill vs without-skill runs.

```json
{
  "metadata": {
    "skill_name": "osdu-qa",
    "timestamp": "2026-03-20T10:30:00Z",
    "evals_run": [1, 2, 3],
    "runs_per_configuration": 3
  },
  "runs": [
    {
      "eval_id": 1,
      "eval_name": "smoke-test-run",
      "configuration": "with_skill",
      "run_number": 1,
      "result": {
        "pass_rate": 1.0,
        "passed": 3,
        "failed": 0,
        "total": 3,
        "time_seconds": 45.0,
        "tokens": 3800
      },
      "expectations": [
        {"text": "...", "passed": true, "evidence": "..."}
      ]
    }
  ],
  "run_summary": {
    "with_skill": {
      "pass_rate": {"mean": 0.95, "stddev": 0.05},
      "time_seconds": {"mean": 45.0, "stddev": 12.0},
      "tokens": {"mean": 3800, "stddev": 400}
    },
    "without_skill": {
      "pass_rate": {"mean": 0.40, "stddev": 0.15},
      "time_seconds": {"mean": 38.0, "stddev": 8.0},
      "tokens": {"mean": 2100, "stddev": 300}
    },
    "delta": {
      "pass_rate": "+0.55",
      "time_seconds": "+7.0",
      "tokens": "+1700"
    }
  }
}
```

---

## routing-evals.json

Tests whether AGENTS.md routing maps prompts to the correct agent.
Located at `tests/evals/routing-evals.json`.

```json
{
  "evals": [
    {
      "query": "add a new Helm chart for the ingestion service",
      "expected_agent": "cimpl",
      "expected_not": ["osdu"]
    },
    {
      "query": "run the smoke tests on azure/ship",
      "expected_agent": "osdu",
      "expected_not": ["cimpl"]
    },
    {
      "query": "what should I focus on today?",
      "expected_agent": "default",
      "expected_not": ["cimpl", "osdu"]
    }
  ]
}
```

**Fields:**
- `evals[].query`: A realistic user prompt
- `evals[].expected_agent`: Which agent should handle this (`"default"`, `"cimpl"`, `"osdu"`)
- `evals[].expected_not`: Agents that should NOT handle this
