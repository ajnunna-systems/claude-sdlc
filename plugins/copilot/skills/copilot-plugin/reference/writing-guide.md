# Writing Effective Copilot Customizations

This guide covers how to write instructions, agents, prompts, and skills that actually work well. These principles apply across all customization types.

## Core Principles

### Explain the Why

LLMs are smart. They have good theory of mind and can go beyond rote instructions when they understand the reasoning. Instead of rigid rules, explain the purpose behind them.

**Rigid (less effective):**
```markdown
ALWAYS use named exports. NEVER use default exports.
```

**Reasoned (more effective):**
```markdown
Use named exports rather than default exports. Named exports enable better IDE
auto-imports, make refactoring easier (renaming propagates automatically), and
prevent inconsistent naming across files where the same thing gets imported
under different names.
```

If you find yourself writing ALWAYS or NEVER in all caps, that's a yellow flag. Reframe as reasoning so the model understands why the constraint matters. The understanding produces more consistent results than the command.

### Be Specific, Not Vague

Vague instructions produce inconsistent results. Specific instructions produce reliable ones.

| Vague | Specific |
|-------|----------|
| "Write clean code" | "Functions should do one thing. If a function needs a comment explaining what the next block does, extract that block into a named function." |
| "Handle errors properly" | "Wrap external API calls in try/catch. Log the error with context (endpoint, params, status code) and throw a typed AppError with a user-facing message." |
| "Follow best practices" | "Use React Query for server state, Zustand for client state. Co-locate query hooks in `hooks/queries/` next to the component that uses them." |

### Show, Don't Just Tell

Examples are more powerful than descriptions. One good example communicates what paragraphs of explanation cannot.

```markdown
## Commit Message Format

Write commit messages as imperative sentences describing the change.

**Example 1:**
Input: Added user authentication with JWT tokens
Output: feat(auth): implement JWT-based authentication

**Example 2:**
Input: Fixed crash when uploading large files
Output: fix(upload): handle files exceeding 100MB size limit
```

### Keep It Lean

Every instruction has a cost — it takes up context and can interfere with other guidance. Remove anything that isn't pulling its weight:

- If Copilot would do the right thing without the instruction, cut it
- If an instruction is never relevant to the files it applies to, move it somewhere more targeted
- If you're adding instructions to fix edge cases, consider whether the edge case is common enough to warrant permanent guidance

### Generalize, Don't Overfit

Customizations that work for a few specific cases but fail on everything else are worse than no customization at all. When writing instructions:

- Address patterns, not instances
- Cover categories of problems, not individual bugs
- If you catch yourself writing a rule for one specific file or function, step back and ask what general principle it represents

## Type-Specific Advice

### Custom Instructions

These apply to every Copilot interaction in the repository. They should be:

- **Universally applicable** — if it only matters for certain file types, use path-specific instructions instead
- **Concise** — aim for 1-2 pages. Every word is loaded into every conversation
- **Non-conflicting** — avoid rules that contradict each other or that different team members would disagree on
- **Stable** — these shouldn't change frequently. If you're updating them weekly, the guidance is probably too specific

Good topics for custom instructions:
- Language and framework choices ("Use TypeScript, not JavaScript")
- Error handling conventions ("All API errors return `{ error: string, code: number }`")
- Testing expectations ("All new features need tests")
- Project structure ("API routes go in `src/routes/`, business logic in `src/services/`")

### Path-Specific Instructions

These activate for matching files, so they can be more detailed and opinionated:

- **Target precisely** — `src/components/**/*.tsx` is better than `**/*.tsx` if the instructions only apply to components
- **Complement, don't repeat** — if custom instructions already say "use TypeScript", don't repeat it here
- **Include code patterns** — since these apply to specific file types, you can show concrete code examples

### Custom Agents

Agents are personas. Write them as if you're briefing a specialist:

- **Clear identity** — "You are a security-focused code reviewer" not "You help with security"
- **Constrained tools** — only grant what's needed. A reviewer shouldn't have `edit`
- **Explicit boundaries** — what the agent should NOT do is as important as what it should do
- **Structured output** — define what the response should look like (severity levels, sections, format)

Common mistake: making agents too broad. "Full-stack development agent" will perform worse than separate "React component agent" and "API development agent" because constraints help focus.

### Prompt Files

Prompts are reusable templates. Design them for repeated use:

- **Good variable names** — `${input:focusArea:e.g., security, performance}` guides the user
- **Graceful empty handling** — design prompts that work even if `${selection}` is empty
- **Context first** — provide background before the task so the model has context
- **One task per prompt** — "review AND refactor AND document" produces worse results than three focused prompts

### Skills

Skills are the most complex customization type. Key considerations:

- **Description is the trigger** — the description field determines when Copilot uses the skill. Make it specific about what the skill does AND when to use it. Be slightly "pushy" — include related keywords and contexts
- **Progressive disclosure** — keep SKILL.md under 500 lines. Put detailed reference material in subdirectories and point to it clearly
- **Bundle repeated work** — if every invocation would write the same helper script, bundle it in `scripts/`
- **Separate concerns** — `references/` for docs loaded into context, `scripts/` for executable code, `assets/` for files used in output

## Anti-Patterns to Avoid

### The Kitchen Sink
Cramming every possible instruction into one file. Split across appropriate customization types instead.

### The Rule Book
Dozens of MUST/NEVER rules without reasoning. Creates brittle behavior and conflicts.

### The Novel
Multi-page instructions that bury important guidance in walls of text. If the model has to read 2000 words to find the relevant instruction, it's too long.

### The Echo Chamber
Instructions that repeat what the model already knows ("write clean, maintainable code"). These waste context without adding value.

### The Contradiction
Instructions that conflict with each other ("always use TypeScript strict mode" + "don't worry about type errors, just make it work"). Audit for consistency.

### The Straight Jacket
Instructions so specific they prevent the model from using good judgment. Leave room for the model to adapt to unusual situations rather than prescribing every possible scenario.
