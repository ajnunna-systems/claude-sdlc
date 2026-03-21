#!/usr/bin/env python3
"""Validate Copilot customization files for correct structure and format.

Usage:
    python scripts/validate.py <path-to-file>
    python scripts/validate.py <path-to-directory>  # validates all customization files

Validates:
    - Custom instructions (.github/copilot-instructions.md)
    - Path-specific instructions (.github/instructions/*.instructions.md)
    - Custom agents (.github/agents/*.agent.md)
    - Prompt files (.github/prompts/*.prompt.md)
    - Skills (.github/skills/*/SKILL.md)
"""

import re
import sys
from pathlib import Path


def parse_frontmatter(content: str) -> tuple[dict | None, str]:
    """Extract YAML frontmatter from markdown content."""
    if not content.startswith("---"):
        return None, content

    end = content.find("---", 3)
    if end == -1:
        return None, content

    frontmatter_text = content[3:end].strip()
    body = content[end + 3:].strip()

    # Simple YAML parsing (no dependency required)
    fm = {}
    for line in frontmatter_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip().strip("'\"")
            fm[key] = value

    return fm, body


def detect_type(path: Path) -> str | None:
    """Detect customization type from file path."""
    name = path.name
    parts = [p for p in path.parts]

    if name == "copilot-instructions.md":
        return "custom-instructions"
    if name.endswith(".instructions.md"):
        return "path-instructions"
    if name.endswith(".agent.md"):
        return "agent"
    if name.endswith(".prompt.md"):
        return "prompt"
    if name == "SKILL.md":
        return "skill"
    return None


class ValidationResult:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str):
        self.errors.append(msg)

    def warn(self, msg: str):
        self.warnings.append(msg)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0

    def __str__(self):
        lines = []
        status = "PASS" if self.passed else "FAIL"
        lines.append(f"[{status}] {self.file_path}")
        for e in self.errors:
            lines.append(f"  ERROR: {e}")
        for w in self.warnings:
            lines.append(f"  WARN:  {w}")
        return "\n".join(lines)


def validate_custom_instructions(path: Path, content: str) -> ValidationResult:
    result = ValidationResult(str(path))
    fm, body = parse_frontmatter(content)

    if fm is not None:
        result.warn("Custom instructions typically don't use frontmatter")

    if not body.strip():
        result.error("File is empty — add instructions for Copilot")

    line_count = len(body.strip().split("\n"))
    if line_count > 100:
        result.warn(f"File is {line_count} lines — consider keeping under 100 lines for best results")

    return result


def validate_path_instructions(path: Path, content: str) -> ValidationResult:
    result = ValidationResult(str(path))
    fm, body = parse_frontmatter(content)

    if fm is None:
        result.error("Missing frontmatter — path-specific instructions require YAML frontmatter with 'applyTo'")
        return result

    if "applyTo" not in fm:
        result.error("Missing 'applyTo' in frontmatter — specify a glob pattern (e.g., applyTo: \"**/*.ts\")")

    apply_to = fm.get("applyTo", "")
    if apply_to:
        # Check common mistakes
        if apply_to.startswith("/"):
            result.warn("Glob pattern starts with '/' — this is usually not needed")
        if ", " in apply_to:
            result.error("Spaces after commas in glob patterns — use '**/*.ts,**/*.tsx' not '**/*.ts, **/*.tsx'")
        if not any(c in apply_to for c in ["*", "?", "["]):
            result.warn(f"Pattern '{apply_to}' has no wildcards — did you mean '**/{apply_to}'?")

    if not body.strip():
        result.error("No instructions in body — add guidelines after the frontmatter")

    return result


def validate_agent(path: Path, content: str) -> ValidationResult:
    result = ValidationResult(str(path))
    fm, body = parse_frontmatter(content)

    if fm is None:
        result.error("Missing frontmatter — agents require YAML frontmatter with 'name' and 'description'")
        return result

    if "name" not in fm:
        result.error("Missing 'name' in frontmatter")

    if "description" not in fm:
        result.error("Missing 'description' in frontmatter")

    name = fm.get("name", "")
    if name and not re.match(r"^[a-z][a-z0-9-]*$", name):
        result.warn(f"Agent name '{name}' — recommend lowercase kebab-case (e.g., 'security-reviewer')")

    desc = fm.get("description", "")
    if desc and len(desc) > 200:
        result.warn(f"Description is {len(desc)} chars — keep concise for the agent selector")

    tools = fm.get("tools", "")
    if tools:
        valid_core_tools = {"read", "search", "edit", "fetch"}
        # Parse tools list from string representation
        tool_list = [t.strip().strip("'\"") for t in tools.strip("[]").split(",")]
        for tool in tool_list:
            tool = tool.strip()
            if not tool:
                continue
            if "/" in tool:
                continue  # MCP tool reference, can't validate
            if tool not in valid_core_tools:
                result.warn(f"Unknown tool '{tool}' — valid core tools: {', '.join(sorted(valid_core_tools))}")

    if not body.strip():
        result.error("No agent instructions in body — describe the agent's role and behavior")

    # Check for variable usage (agents don't support variables)
    if "${" in body and ("${file}" in body or "${selection}" in body or "${input:" in body):
        result.warn("Agent files don't support variable substitution (${file}, ${selection}, etc.) — use prompt files for variables")

    return result


def validate_prompt(path: Path, content: str) -> ValidationResult:
    result = ValidationResult(str(path))
    fm, body = parse_frontmatter(content)

    # Frontmatter is optional for prompts
    if fm:
        if "name" not in fm:
            result.warn("Consider adding 'name' to frontmatter for the prompt selector")
        if "description" not in fm:
            result.warn("Consider adding 'description' to frontmatter")

        agent = fm.get("agent", "")
        if agent:
            valid_agents = {"ask", "edit", "agent"}
            if agent not in valid_agents and not agent.startswith("@"):
                result.warn(f"Agent '{agent}' — built-in options are: {', '.join(sorted(valid_agents))} (or a custom agent name)")

    if not body.strip():
        result.error("No prompt content — add the prompt template after frontmatter")

    # Check for valid variable syntax
    var_pattern = re.findall(r"\$\{([^}]*)\}", body)
    valid_builtins = {
        "file", "fileBasename", "fileBasenameNoExtension", "fileDirname",
        "fileExtname", "relativeFile", "selection", "selectedText",
        "lineNumber", "workspaceFolder", "workspaceFolderBasename"
    }
    for var in var_pattern:
        if var.startswith("input:"):
            parts = var.split(":", 2)
            if len(parts) < 2 or not parts[1]:
                result.warn(f"Input variable '${{input:}}' needs a name — use ${{input:name:placeholder}}")
        elif var not in valid_builtins:
            result.warn(f"Unknown variable '${{{var}}}' — check reference/variables-reference.md")

    return result


def validate_skill(path: Path, content: str) -> ValidationResult:
    result = ValidationResult(str(path))
    fm, body = parse_frontmatter(content)

    if fm is None:
        result.error("Missing frontmatter — skills require YAML frontmatter with 'name' and 'description'")
        return result

    if "name" not in fm:
        result.error("Missing 'name' in frontmatter")

    if "description" not in fm:
        result.error("Missing 'description' in frontmatter")

    name = fm.get("name", "")
    if name:
        if not re.match(r"^[a-z][a-z0-9-]*$", name):
            result.warn(f"Skill name '{name}' — recommend lowercase kebab-case (e.g., 'api-generator')")
        if len(name) > 64:
            result.error(f"Skill name is {len(name)} chars — max 64")

    desc = fm.get("description", "")
    if desc and len(desc) > 1024:
        result.error(f"Description is {len(desc)} chars — max 1024")
    elif desc and len(desc) < 20:
        result.warn("Description seems very short — include what the skill does AND when to use it")
    if desc and "<" in desc:
        result.warn("Description contains '<' — angle brackets may cause parsing issues")

    if not body.strip():
        result.error("No skill instructions in body")

    line_count = len(body.strip().split("\n"))
    if line_count > 500:
        result.warn(f"SKILL.md is {line_count} lines — consider moving detailed content to references/")

    # Check for resource references
    skill_dir = path.parent
    if "scripts/" in body or "examples/" in body or "reference/" in body or "templates/" in body:
        for ref_dir in ["scripts", "examples", "reference", "references", "templates", "assets"]:
            if f"{ref_dir}/" in body:
                ref_path = skill_dir / ref_dir
                if not ref_path.exists():
                    result.warn(f"Body references '{ref_dir}/' but directory doesn't exist at {ref_path}")

    return result


VALIDATORS = {
    "custom-instructions": validate_custom_instructions,
    "path-instructions": validate_path_instructions,
    "agent": validate_agent,
    "prompt": validate_prompt,
    "skill": validate_skill,
}


def validate_file(path: Path) -> ValidationResult | None:
    file_type = detect_type(path)
    if file_type is None:
        return None

    content = path.read_text(encoding="utf-8")
    validator = VALIDATORS[file_type]
    return validator(path, content)


def find_customization_files(directory: Path) -> list[Path]:
    """Find all Copilot customization files in a directory tree."""
    files = []

    # Custom instructions
    ci = directory / ".github" / "copilot-instructions.md"
    if ci.exists():
        files.append(ci)

    # Path-specific instructions
    instr_dir = directory / ".github" / "instructions"
    if instr_dir.exists():
        files.extend(instr_dir.glob("*.instructions.md"))

    # Agents
    agents_dir = directory / ".github" / "agents"
    if agents_dir.exists():
        files.extend(agents_dir.glob("*.agent.md"))

    # Prompts
    prompts_dir = directory / ".github" / "prompts"
    if prompts_dir.exists():
        files.extend(prompts_dir.glob("*.prompt.md"))

    # Skills
    skills_dir = directory / ".github" / "skills"
    if skills_dir.exists():
        files.extend(skills_dir.glob("*/SKILL.md"))

    return sorted(files)


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/validate.py <path-to-file-or-directory>")
        print()
        print("Validates Copilot customization files for correct structure and format.")
        print()
        print("Examples:")
        print("  python scripts/validate.py .github/agents/reviewer.agent.md")
        print("  python scripts/validate.py .github/  # validates all customizations")
        print("  python scripts/validate.py .         # validates from project root")
        sys.exit(1)

    target = Path(sys.argv[1])

    if not target.exists():
        print(f"Error: {target} does not exist")
        sys.exit(1)

    results = []

    if target.is_file():
        result = validate_file(target)
        if result is None:
            print(f"Cannot determine customization type for: {target}")
            print("Expected one of: copilot-instructions.md, *.instructions.md, *.agent.md, *.prompt.md, SKILL.md")
            sys.exit(1)
        results.append(result)
    else:
        files = find_customization_files(target)
        if not files:
            # Also try the path itself as a .github directory
            if target.name == ".github":
                files = find_customization_files(target.parent)
            if not files:
                print(f"No Copilot customization files found in {target}")
                print("Looking for: .github/copilot-instructions.md, .github/instructions/, .github/agents/, .github/prompts/, .github/skills/")
                sys.exit(0)

        for f in files:
            result = validate_file(f)
            if result:
                results.append(result)

    # Print results
    total_errors = 0
    total_warnings = 0
    for r in results:
        print(r)
        total_errors += len(r.errors)
        total_warnings += len(r.warnings)
        print()

    # Summary
    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed
    print(f"Validated {len(results)} file(s): {passed} passed, {failed} failed")
    if total_warnings:
        print(f"  {total_warnings} warning(s)")
    if total_errors:
        print(f"  {total_errors} error(s)")

    sys.exit(1 if total_errors > 0 else 0)


if __name__ == "__main__":
    main()
