# Prompt File Template

Copy to: `.github/prompts/{prompt-name}.prompt.md`

---

```yaml
---
name: {prompt-name}
description: {Brief description shown in prompt selector}
argument-hint: {hint for arguments}
agent: {agent type: ask, edit, agent, or custom agent name}
model: {optional: GPT-4o, etc.}
tools: ['tool1', 'tool2']
---
```

{Your prompt content here with variables}

## Variable Reference

- `${file}` - Current file path
- `${fileBasename}` - File name only
- `${selection}` - Selected text
- `${workspaceFolder}` - Workspace root
- `${input:name:placeholder}` - User input

---

## Example Prompts

### Code Review Prompt
```yaml
---
name: code-review
description: Performs a thorough code review of the current file
argument-hint: [focus-area]
agent: ask
tools: ['search/codebase']
---

Review the following code in ${file}:

\`\`\`
${selection}
\`\`\`

Focus areas:
1. Code quality and maintainability
2. Potential bugs or edge cases
3. Performance considerations
4. Security issues

${input:additionalFocus:Any specific areas to focus on?}

Provide actionable feedback with:
- Clear explanation of the issue
- Suggested fix with code example
- Priority level (Critical/High/Medium/Low)
```

### Generate Tests Prompt
```yaml
---
name: generate-tests
description: Generate unit tests for selected code
agent: edit
tools: ['read', 'search']
---

Generate comprehensive unit tests for the following code:

File: ${file}
\`\`\`
${selection}
\`\`\`

Requirements:
1. Follow existing test patterns in the project
2. Include edge cases
3. Test error handling
4. Use descriptive test names

Testing framework: ${input:framework:e.g., Jest, pytest, go test}
```

### Explain Code Prompt
```yaml
---
name: explain-code
description: Get a detailed explanation of selected code
agent: ask
---

Explain the following code in detail:

\`\`\`
${selection}
\`\`\`

From file: ${relativeFile}

Please provide:
1. High-level overview of what this code does
2. Step-by-step breakdown of the logic
3. Any notable patterns or techniques used
4. Potential issues or improvements

Target audience: ${input:audience:e.g., junior developer, code reviewer}
```

### Refactor Code Prompt
```yaml
---
name: refactor
description: Refactor selected code for better quality
agent: edit
tools: ['read', 'search']
---

Refactor the following code:

\`\`\`
${selection}
\`\`\`

File: ${file}

Refactoring goals:
${input:goals:e.g., improve readability, extract functions, reduce complexity}

Constraints:
- Maintain existing behavior
- Follow project coding standards
- Keep the same public interface
```

### Generate Documentation Prompt
```yaml
---
name: generate-docs
description: Generate documentation for code
agent: edit
---

Generate documentation for the following code:

\`\`\`
${selection}
\`\`\`

Documentation style: ${input:style:e.g., JSDoc, Python docstring, GoDoc}

Include:
1. Brief description
2. Parameter descriptions
3. Return value description
4. Usage examples
5. Any important notes or warnings
```

### Debug Helper Prompt
```yaml
---
name: debug
description: Help debug an issue
agent: ask
tools: ['read', 'search']
---

Help me debug this issue in ${file}:

Error/Problem:
${input:error:Paste the error message or describe the issue}

Relevant code:
\`\`\`
${selection}
\`\`\`

Please:
1. Analyze the potential causes
2. Suggest debugging steps
3. Propose fixes
4. Explain why the issue occurred
```

### API Endpoint Prompt
```yaml
---
name: create-endpoint
description: Create a new API endpoint
agent: edit
tools: ['read', 'search']
---

Create a new API endpoint in ${workspaceFolder}:

Endpoint details:
- Method: ${input:method:GET, POST, PUT, DELETE}
- Path: ${input:path:e.g., /api/users/:id}
- Description: ${input:description:What does this endpoint do?}

Requirements:
1. Follow existing API patterns in the project
2. Include input validation
3. Add proper error handling
4. Include TypeScript types (if applicable)
5. Add basic tests
```
