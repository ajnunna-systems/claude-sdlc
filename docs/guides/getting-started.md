# Getting Started

This guide walks through installing the claude-sdlc plugin marketplace and running your first commands.

## Prerequisites

- **Claude Code** CLI installed and authenticated
- **Git** and a GitHub/GitLab account for full workflow commands
- **Python 3.11+** and [uv](https://docs.astral.sh/uv/) if you intend to run tests or the CLI tool

## Install the Marketplace

Claude Code supports plugin marketplaces — a single URL that indexes multiple plugins you can browse and install from. Add this repo as a marketplace source:

```bash
/plugin marketplace add https://github.com/danielscholl/claude-sdlc
```

See the [Claude Code plugin marketplace docs](https://code.claude.com/docs/en/plugin-marketplaces#test-locally-before-distribution) for how marketplace resolution works.

## Install Plugins

Install whichever plugins you need. Each is independent.

```bash
# Core development lifecycle automation
/plugin install sdlc

# Multi-agent team bootstrapper
/plugin install cadre

# Plugin quality testing framework
/plugin install skilltest

# GitHub Copilot CLI plugin builder
/plugin install copilot
```

You can install all four or just the ones relevant to your workflow. `sdlc` is the most broadly useful starting point.

## Verify Installation

After installing, confirm the commands are available:

```bash
/sdlc:prime
```

This runs a codebase analysis on your current project and summarises what it finds — a safe, read-only first command that exercises the plugin end to end.

## Your First Workflow

The fastest way to see the value of `sdlc` is to run the spec-first workflow on something real:

```bash
# 1. Understand your codebase
/sdlc:prime

# 2. Create a spec for what you want to change
/sdlc:feature add user profile page

# 3. Review the generated spec in .claude/specs/
# Edit it if anything looks wrong

# 4. Implement it
/sdlc:implement .claude/specs/feature-user-profile-page.md

# 5. Create a branch, commit, and open a PR
/sdlc:branch .claude/specs/feature-user-profile-page.md
/sdlc:commit .claude/specs/feature-user-profile-page.md
/sdlc:pull_request .claude/specs/feature-user-profile-page.md
```

See [sdlc-workflow.md](sdlc-workflow.md) for a full explanation of each step and when to use which command.

## Setting Up a Multi-Agent Team (Optional)

If you installed `cadre`, you can bootstrap a team of specialised agents tailored to your project:

```bash
/cadre:init
```

This analyses your codebase and generates `.claude/agents/*.md` files that `sdlc` commands will use automatically. See [cadre-setup.md](cadre-setup.md) for what this does and what to expect.

## CLI Tool (Automation)

The `sdlc` Python package enables autonomous SDLC execution triggered by GitHub issue comments — useful for teams that want to automate the spec → implement → PR cycle from GitHub.

```bash
# Install
uv tool install git+https://github.com/danielscholl/claude-sdlc

# Verify
sdlc --help
sdlc health

# Start the GitHub webhook watcher
sdlc watcher --port 8001
```

Then comment on any GitHub issue:

```
sdlc /feature add dark mode
sdlc /bug fix login error
sdlc /feature add export to CSV --plan-only
```

See [sdlc/README.md](../../sdlc/README.md) for environment variables and configuration.
