# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "rich",
# ]
# ///
"""
Claude Code Plugin Validator

Validates plugin structure, agents, skills, commands, MCP config, and
cross-references against Claude Code plugin conventions.

Usage:
    uv run validate.py                    # validate plugin in current directory
    uv run validate.py --root /path/to    # validate plugin at specific path
    uv run validate.py --json             # JSON output
    uv run validate.py agents/            # validate just agents
    uv run validate.py skills/brain/      # validate one skill
"""

import json
import re
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()


# =============================================================================
# Frontmatter Parser (no PyYAML dependency)
# =============================================================================

def parse_frontmatter(content: str) -> tuple[dict | None, str]:
    """Extract YAML frontmatter from markdown content.

    Handles simple key: value pairs and multiline values using | or >.
    Does NOT handle nested objects or lists — use full YAML parser for that.
    """
    if not content.startswith("---"):
        return None, content

    end = content.find("\n---", 3)
    if end == -1:
        return None, content

    frontmatter_text = content[3:end].strip()
    body = content[end + 4:].strip()

    fm: dict[str, str] = {}
    current_key = None
    current_value_lines: list[str] = []
    is_block_scalar = False

    for line in frontmatter_text.split("\n"):
        stripped = line.strip()

        # Skip comments and empty lines in non-block context
        if not is_block_scalar and (not stripped or stripped.startswith("#")):
            continue

        # Check for new key: value pair (not indented)
        if not line.startswith(" ") and not line.startswith("\t") and ":" in line:
            # Save previous key
            if current_key is not None:
                fm[current_key] = "\n".join(current_value_lines).strip()

            key, _, value = line.partition(":")
            current_key = key.strip()
            value = value.strip().strip("'\"")

            if value in ("|", ">", ">-"):
                is_block_scalar = True
                current_value_lines = []
            else:
                is_block_scalar = False
                current_value_lines = [value]
        elif is_block_scalar and current_key:
            current_value_lines.append(line.strip())
        elif current_key and is_block_scalar:
            current_value_lines.append(stripped)

    # Save last key
    if current_key is not None:
        fm[current_key] = "\n".join(current_value_lines).strip()

    return fm, body


# =============================================================================
# Validation Result
# =============================================================================

class ValidationResult:
    """Collects errors and warnings for a single validation target."""

    def __init__(self, target: str):
        self.target = target
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str):
        self.errors.append(msg)

    def warn(self, msg: str):
        self.warnings.append(msg)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> dict:
        return {
            "target": self.target,
            "passed": self.passed,
            "errors": self.errors,
            "warnings": self.warnings,
        }


# =============================================================================
# Validators
# =============================================================================

def validate_plugin_json(root: Path) -> ValidationResult:
    """Validate .claude-plugin/plugin.json manifest."""
    result = ValidationResult(".claude-plugin/plugin.json")
    path = root / ".claude-plugin" / "plugin.json"

    if not path.exists():
        result.error(".claude-plugin/plugin.json not found at plugin root")
        return result

    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        result.error(f"Invalid JSON: {e}")
        return result

    # Required fields
    required = ["name", "description", "version"]
    for field in required:
        if field not in data:
            result.error(f"Missing required field: {field}")
        elif not isinstance(data[field], str) or not data[field].strip():
            result.error(f"Field '{field}' must be a non-empty string")

    # Version format
    version = data.get("version", "")
    if version and not re.match(r"^\d+\.\d+\.\d+", version):
        result.error(f"Version '{version}' must follow semver (X.Y.Z)")

    # Agent references
    agents = data.get("agents", [])
    if isinstance(agents, list):
        for agent_path in agents:
            if not (root / agent_path).exists():
                result.error(f"Agent path '{agent_path}' does not exist")
    elif agents:
        result.warn("'agents' should be an array of file paths")

    # Author
    author = data.get("author")
    if not author:
        result.warn("No 'author' field")
    elif isinstance(author, dict) and not author.get("name"):
        result.warn("Author object missing 'name'")

    # License
    if not data.get("license"):
        result.warn("No 'license' field")

    return result


def validate_mcp_json(root: Path) -> ValidationResult:
    """Validate .mcp.json MCP server configuration."""
    result = ValidationResult(".mcp.json")
    path = root / ".mcp.json"

    if not path.exists():
        result.warn(".mcp.json not found (optional)")
        return result

    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        result.error(f"Invalid JSON: {e}")
        return result

    servers = data.get("mcpServers", {})
    if not servers:
        result.warn("No MCP servers defined")
        return result

    for name, config in servers.items():
        has_command = "command" in config
        has_url = "url" in config

        if not has_command and not has_url:
            result.error(f"Server '{name}': must have 'command' or 'url'")

        if has_command:
            if not isinstance(config["command"], str):
                result.error(f"Server '{name}': 'command' must be a string")
            args = config.get("args", [])
            if not isinstance(args, list):
                result.error(f"Server '{name}': 'args' must be an array")

    return result


def validate_claude_md(root: Path) -> ValidationResult:
    """Validate CLAUDE.md project instructions file (optional)."""
    result = ValidationResult("CLAUDE.md")
    path = root / "CLAUDE.md"

    if not path.exists():
        result.warn("No CLAUDE.md found (optional but recommended)")
        return result

    content = path.read_text()
    if len(content.strip()) < 50:
        result.warn("CLAUDE.md is very short — consider adding project context")

    return result


def validate_agent_file(path: Path, root: Path) -> ValidationResult:
    """Validate a single agent .md file."""
    result = ValidationResult(str(path.relative_to(root)))
    content = path.read_text()
    fm, body = parse_frontmatter(content)

    # Must have frontmatter
    if fm is None:
        result.error("Missing YAML frontmatter (---)")
        return result

    # Required fields
    name = fm.get("name", "").strip()
    description = fm.get("description", "").strip()

    if not name:
        result.error("Missing required field: name")
    else:
        # Naming convention: lowercase with hyphens
        if name != name.lower():
            result.error(f"Agent name '{name}' must be lowercase")
        if " " in name:
            result.error(f"Agent name '{name}' must not contain spaces (use hyphens)")

    if not description:
        result.error("Missing required field: description")
    elif len(description) > 500:
        result.warn(f"Description is {len(description)} chars (consider shortening)")

    # Body content
    if not body or len(body) < 50:
        result.warn("Agent body is very short — should describe capabilities and scope")

    return result


def validate_command_file(path: Path, root: Path) -> ValidationResult:
    """Validate a command .md file."""
    result = ValidationResult(str(path.relative_to(root)))
    content = path.read_text()
    fm, body = parse_frontmatter(content)

    if fm is None:
        # Commands may use $ARGUMENTS or other patterns without frontmatter
        # This is acceptable in Claude Code
        if not body and not content.strip():
            result.error("Command file is empty")
        return result

    description = fm.get("description", "").strip()
    if not description:
        result.warn("Command missing 'description' in frontmatter")

    if not body and not content.strip():
        result.error("Command body is empty")

    return result


def validate_skill(skill_dir: Path, root: Path) -> ValidationResult:
    """Validate a skill directory."""
    result = ValidationResult(str(skill_dir.relative_to(root)))
    skill_md = skill_dir / "SKILL.md"

    if not skill_md.exists():
        result.error("Missing SKILL.md")
        return result

    content = skill_md.read_text()
    fm, body = parse_frontmatter(content)

    # Must have frontmatter
    if fm is None:
        result.error("Missing YAML frontmatter (---)")
        return result

    # Required fields
    name = fm.get("name", "").strip()
    description = fm.get("description", "").strip()

    if not name:
        result.error("Missing required field: name")
    else:
        # Naming convention: lowercase with hyphens
        if not re.match(r"^[a-z][a-z0-9-]*$", name):
            result.error(f"Skill name '{name}' must be lowercase alphanumeric with hyphens")
        if len(name) > 64:
            result.error(f"Skill name '{name}' exceeds 64 character limit")

        # Name should match directory name
        if skill_dir.name != name:
            result.warn(
                f"Directory name '{skill_dir.name}' doesn't match "
                f"frontmatter name '{name}'"
            )

    if not description:
        result.error("Missing required field: description")
    elif len(description) < 20:
        result.warn("Description is very short — should explain what AND when to use")
    elif len(description) > 1024:
        result.warn(f"Description is {len(description)} chars (may be truncated)")

    # Body content
    if not body or len(body) < 50:
        result.warn("Skill body is very short — should contain instructions")

    # Check for references to THIS skill's own scripts/ directory
    own_scripts_pattern = re.compile(
        rf"(?:skills/{re.escape(skill_dir.name)}/scripts/|^scripts/)",
        re.MULTILINE,
    )
    if own_scripts_pattern.search(content):
        scripts_dir = skill_dir / "scripts"
        if not scripts_dir.is_dir():
            result.error(
                f"SKILL.md references {skill_dir.name}/scripts/ "
                f"but directory doesn't exist"
            )

    # Check for references to THIS skill's own reference/ directory
    own_ref_pattern = re.compile(
        rf"(?:skills/{re.escape(skill_dir.name)}/references?/|"
        rf"\breferences?/[a-z])",
        re.MULTILINE,
    )
    if own_ref_pattern.search(content):
        ref_dir = skill_dir / "reference"
        refs_dir = skill_dir / "references"
        if not ref_dir.is_dir() and not refs_dir.is_dir():
            result.warn("SKILL.md references reference docs but directory doesn't exist")

    return result


def validate_cross_references(root: Path) -> ValidationResult:
    """Validate cross-references between plugin components."""
    result = ValidationResult("cross-references")

    # Collect all agent names from agent files
    agent_names = set()
    agents_dir = root / "agents"
    if agents_dir.is_dir():
        for f in agents_dir.glob("*.md"):
            content = f.read_text()
            fm, _ = parse_frontmatter(content)
            if fm and fm.get("name"):
                agent_names.add(fm["name"].strip())

    # Collect all skill names
    skill_names = set()
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in sorted(skills_dir.iterdir()):
            skill_md = d / "SKILL.md"
            if skill_md.exists():
                content = skill_md.read_text()
                fm, _ = parse_frontmatter(content)
                if fm and fm.get("name"):
                    skill_names.add(fm["name"].strip())

    # Check plugin.json agent references match actual files
    plugin_json = root / ".claude-plugin" / "plugin.json"
    if plugin_json.exists():
        data = json.loads(plugin_json.read_text())
        declared_agents = data.get("agents", [])
        if isinstance(declared_agents, list):
            for agent_path in declared_agents:
                resolved = root / agent_path
                if resolved.exists():
                    content = resolved.read_text()
                    fm, _ = parse_frontmatter(content)
                    if fm and fm.get("name"):
                        name = fm["name"].strip()
                        if name not in agent_names:
                            result.warn(
                                f"Agent '{name}' declared in plugin.json "
                                f"but not found in agents/"
                            )

    # Check for duplicate names across agents and skills
    overlap = agent_names & skill_names
    if overlap:
        for name in overlap:
            result.warn(f"Name '{name}' used by both an agent and a skill")

    return result


def validate_orphans(root: Path) -> ValidationResult:
    """Detect files that may indicate structural issues."""
    result = ValidationResult("orphan-detection")

    # Check for common orphan patterns
    for pattern, description in [
        ("AGENTS.md", "AGENTS.md found (Copilot CLI convention — Claude Code uses CLAUDE.md)"),
    ]:
        if (root / pattern).exists():
            result.warn(description)

    # Check for skill directories without SKILL.md
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in sorted(skills_dir.iterdir()):
            if d.is_dir() and not (d / "SKILL.md").exists():
                result.warn(f"Directory skills/{d.name}/ has no SKILL.md")

    return result


# =============================================================================
# Runner
# =============================================================================

def run_full_validation(root: Path) -> list[ValidationResult]:
    """Run all validators on the plugin."""
    results = []

    results.append(validate_plugin_json(root))
    results.append(validate_mcp_json(root))
    results.append(validate_claude_md(root))

    # Agents
    agents_dir = root / "agents"
    if agents_dir.is_dir():
        for f in sorted(agents_dir.glob("*.md")):
            results.append(validate_agent_file(f, root))

    # Skills
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in sorted(skills_dir.iterdir()):
            if d.is_dir() and (d / "SKILL.md").exists():
                results.append(validate_skill(d, root))

    # Commands
    commands_dir = root / "commands"
    if commands_dir.is_dir():
        for f in sorted(commands_dir.glob("*.md")):
            results.append(validate_command_file(f, root))

    results.append(validate_cross_references(root))
    results.append(validate_orphans(root))

    return results


def run_targeted_validation(target: Path, root: Path) -> list[ValidationResult]:
    """Run validation on a specific file or directory."""
    results = []

    if target.is_file():
        if target.parent.name == "agents":
            results.append(validate_agent_file(target, root))
        elif target.name == "SKILL.md":
            results.append(validate_skill(target.parent, root))
        elif target.name == "plugin.json":
            results.append(validate_plugin_json(target.parent.parent))
        elif target.name == ".mcp.json":
            results.append(validate_mcp_json(target.parent))
        elif target.name == "CLAUDE.md":
            results.append(validate_claude_md(target.parent))
        elif target.parent.name == "commands":
            results.append(validate_command_file(target, root))
    elif target.is_dir():
        # Check if it's an agents directory
        agent_files = list(target.glob("*.md"))
        if target.name == "agents" and agent_files:
            for f in sorted(agent_files):
                results.append(validate_agent_file(f, root))
        # Check if it's a skill directory
        elif (target / "SKILL.md").exists():
            results.append(validate_skill(target, root))
        # Check if it's the skills root
        elif target.name == "skills":
            for d in sorted(target.iterdir()):
                if d.is_dir() and (d / "SKILL.md").exists():
                    results.append(validate_skill(d, root))
        # Check if it's a commands directory
        elif target.name == "commands":
            for f in sorted(target.glob("*.md")):
                results.append(validate_command_file(f, root))

    return results


def display_results(results: list[ValidationResult], output_json: bool = False):
    """Display validation results."""
    if output_json:
        output = {
            "passed": all(r.passed for r in results),
            "total": len(results),
            "errors": sum(len(r.errors) for r in results),
            "warnings": sum(len(r.warnings) for r in results),
            "results": [r.to_dict() for r in results],
        }
        console.print_json(json.dumps(output))
        return

    # Summary table
    table = Table(title="Plugin Validation Results")
    table.add_column("Target", style="cyan", max_width=40)
    table.add_column("Status", justify="center")
    table.add_column("Errors", justify="right", style="red")
    table.add_column("Warnings", justify="right", style="yellow")

    for r in results:
        status = "[green]PASS[/green]" if r.passed else "[red]FAIL[/red]"
        table.add_row(r.target, status, str(len(r.errors)), str(len(r.warnings)))

    console.print(table)

    # Detail section for errors and warnings
    has_issues = any(r.errors or r.warnings for r in results)
    if has_issues:
        console.print()
        for r in results:
            if r.errors or r.warnings:
                status_color = "red" if r.errors else "yellow"
                console.print(f"[bold {status_color}]{r.target}[/bold {status_color}]")
                for e in r.errors:
                    console.print(f"  [red]ERROR:[/red] {e}")
                for w in r.warnings:
                    console.print(f"  [yellow]WARN:[/yellow]  {w}")
                console.print()

    # Summary line
    total_errors = sum(len(r.errors) for r in results)
    total_warnings = sum(len(r.warnings) for r in results)
    passed = all(r.passed for r in results)

    if passed and total_warnings == 0:
        console.print("[bold green]All checks passed.[/bold green]")
    elif passed:
        console.print(
            f"[bold green]All checks passed[/bold green] "
            f"with [yellow]{total_warnings} warning(s)[/yellow]."
        )
    else:
        console.print(
            f"[bold red]{total_errors} error(s)[/bold red], "
            f"[yellow]{total_warnings} warning(s)[/yellow]."
        )

    return passed


def main():
    """Entry point."""
    args = sys.argv[1:]
    output_json = "--json" in args
    args = [a for a in args if a != "--json"]

    # Extract --root flag
    root = Path.cwd()
    if "--root" in args:
        idx = args.index("--root")
        if idx + 1 < len(args):
            root = Path(args[idx + 1]).resolve()
            args = args[:idx] + args[idx + 2:]
        else:
            console.print("[red]Error:[/red] --root requires a path argument")
            raise SystemExit(1)

    if not root.exists():
        console.print(f"[red]Error:[/red] {root} does not exist")
        raise SystemExit(1)

    if args:
        target = (root / args[0]).resolve()
        if not target.exists():
            console.print(f"[red]Error:[/red] {target} does not exist")
            raise SystemExit(1)
        results = run_targeted_validation(target, root)
    else:
        results = run_full_validation(root)

    passed = display_results(results, output_json)
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
