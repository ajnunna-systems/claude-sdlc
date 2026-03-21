# Copilot CLI Hooks Specification

Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/use-hooks

## Overview

Hooks execute custom shell commands at predetermined points during agent execution.
Configured in `hooks.json`, referenced from plugin.json via the `hooks` field.

## Hook Types

| Trigger | When it fires |
|---------|---------------|
| sessionStart | Session begins |
| sessionEnd | Session concludes |
| userPromptSubmitted | After user submits a prompt |
| preToolUse | Before the agent uses a tool |
| postToolUse | After tool execution completes |
| errorOccurred | When errors arise during execution |

## Configuration Structure

```json
{
  "version": 1,
  "hooks": {
    "sessionStart": [],
    "sessionEnd": [],
    "userPromptSubmitted": [],
    "preToolUse": [],
    "postToolUse": [],
    "errorOccurred": []
  }
}
```

## Hook Entry Format

Each hook entry is an object:

```json
{
  "type": "command",
  "bash": "echo 'Session started at $(date)' >> /tmp/copilot.log",
  "powershell": "Write-Output \"Session started\" >> C:\\temp\\copilot.log",
  "cwd": ".",
  "timeoutSec": 30,
  "env": {
    "MY_VAR": "value"
  }
}
```

| Property | Required | Default | Notes |
|----------|----------|---------|-------|
| type | Yes | — | Must be `"command"` |
| bash | Yes* | — | Unix shell command (*or powershell) |
| powershell | Yes* | — | Windows command (*or bash) |
| cwd | No | `.` | Working directory |
| timeoutSec | No | 30 | Maximum execution time |
| env | No | `{}` | Environment variables |

## Loading

Hooks are loaded from the current working directory (not from a fixed repo path).

## Debugging

- Enable verbose logging with `set -x` in bash scripts
- Test locally by piping sample JSON input
- Use `jq -c` for JSON validation in Unix hooks

## Common Issues

- **Non-executing**: Check file location, valid JSON, executable permissions, shebangs
- **Timeouts**: Increase `timeoutSec` or optimize script performance
- **Invalid JSON output**: Use `jq -c` (Unix) or `ConvertTo-Json -Compress` (Windows)
