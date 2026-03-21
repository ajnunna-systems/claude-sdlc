# Path-Specific Instructions Template

Copy to: `.github/instructions/{name}.instructions.md`

---

```yaml
---
applyTo: "{glob-pattern}"
---
```

# {Context Name} Guidelines

## Purpose

These instructions apply to files matching: `{glob-pattern}`

## Key Principles

1. {Principle 1}
2. {Principle 2}
3. {Principle 3}

## Code Style

### Naming Conventions
- {Naming rule 1}
- {Naming rule 2}

### Structure
- {Structure rule 1}
- {Structure rule 2}

## Patterns to Use

### {Pattern Name}
```{language}
// Example of correct usage
{code example}
```

## Anti-Patterns to Avoid

### {Anti-pattern Name}
```{language}
// WRONG
{bad example}

// CORRECT
{good example}
```

## Testing Requirements

- {Testing requirement 1}
- {Testing requirement 2}

## Common Issues

| Issue | Solution |
|-------|----------|
| {Issue 1} | {Solution 1} |
| {Issue 2} | {Solution 2} |

---

## Example Configurations

### TypeScript/React Components
```yaml
---
applyTo: "**/*.tsx,**/*.ts"
---
```

### Python Files
```yaml
---
applyTo: "**/*.py"
---
```

### Test Files
```yaml
---
applyTo: "**/tests/**,**/*.test.*,**/*.spec.*"
---
```

### API Routes
```yaml
---
applyTo: "src/routes/**,src/api/**"
---
```

### Configuration Files
```yaml
---
applyTo: "**/*.json,**/*.yaml,**/*.yml"
excludeAgent: "code-review"
---
```
