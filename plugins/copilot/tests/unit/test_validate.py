# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "pytest",
# ]
# ///
"""
Tests for the Copilot CLI plugin validator.

Validates that the Copilot validator correctly checks customization files
(agents, skills, prompts, instructions) against Copilot CLI conventions.

Run with:
    uv run pytest plugins/copilot/tests/unit/test_validate.py -v
"""

import sys
from pathlib import Path

import pytest

# Add scripts dir to path
sys.path.insert(
    0,
    str(Path(__file__).parent.parent.parent / "skills" / "copilot-plugin" / "scripts"),
)
from validate import (
    detect_type,
    parse_frontmatter,
    validate_agent,
    validate_custom_instructions,
    validate_path_instructions,
    validate_prompt,
    validate_skill,
)


# =============================================================================
# Frontmatter Parser Tests
# =============================================================================


class TestParseFrontmatter:
    def test_simple_frontmatter(self):
        content = "---\nname: test\ndescription: A test\n---\nBody here"
        fm, body = parse_frontmatter(content)
        assert fm is not None
        assert fm["name"] == "test"
        assert fm["description"] == "A test"
        assert "Body here" in body

    def test_no_frontmatter(self):
        content = "# Just a heading\n\nSome content"
        fm, body = parse_frontmatter(content)
        assert fm is None

    def test_quoted_values(self):
        content = '---\nname: "my-skill"\ndescription: \'A skill\'\n---\nBody'
        fm, body = parse_frontmatter(content)
        assert fm["name"] == "my-skill"
        assert fm["description"] == "A skill"

    def test_empty_body(self):
        content = "---\nname: test\n---\n"
        fm, body = parse_frontmatter(content)
        assert fm is not None


# =============================================================================
# Type Detection Tests
# =============================================================================


class TestDetectType:
    def test_custom_instructions(self):
        assert detect_type(Path(".github/copilot-instructions.md")) == "custom-instructions"

    def test_path_instructions(self):
        assert detect_type(Path(".github/instructions/typescript.instructions.md")) == "path-instructions"

    def test_agent(self):
        assert detect_type(Path(".github/agents/reviewer.agent.md")) == "agent"

    def test_prompt(self):
        assert detect_type(Path(".github/prompts/refactor.prompt.md")) == "prompt"

    def test_skill(self):
        assert detect_type(Path(".github/skills/deploy/SKILL.md")) == "skill"

    def test_unknown(self):
        assert detect_type(Path("README.md")) is None

    def test_regular_md_not_detected(self):
        assert detect_type(Path("docs/guide.md")) is None


# =============================================================================
# Custom Instructions Tests
# =============================================================================


class TestCustomInstructions:
    def test_valid_instructions(self):
        content = "# Project Guidelines\n\nUse TypeScript strict mode.\nPrefer named exports."
        result = validate_custom_instructions(Path("copilot-instructions.md"), content)
        assert result.passed

    def test_empty_instructions(self):
        content = ""
        result = validate_custom_instructions(Path("copilot-instructions.md"), content)
        assert not result.passed

    def test_frontmatter_warns(self):
        content = "---\ntitle: test\n---\n\nSome instructions here."
        result = validate_custom_instructions(Path("copilot-instructions.md"), content)
        assert result.passed
        assert any("frontmatter" in w.lower() for w in result.warnings)

    def test_long_instructions_warns(self):
        content = "\n".join([f"Line {i}: instruction" for i in range(120)])
        result = validate_custom_instructions(Path("copilot-instructions.md"), content)
        assert result.passed
        assert any("lines" in w for w in result.warnings)


# =============================================================================
# Path-specific Instructions Tests
# =============================================================================


class TestPathInstructions:
    def test_valid_path_instructions(self):
        content = '---\napplyTo: "**/*.ts"\n---\n\nUse strict TypeScript conventions.'
        result = validate_path_instructions(Path("typescript.instructions.md"), content)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_frontmatter(self):
        content = "# No frontmatter\n\nJust instructions"
        result = validate_path_instructions(Path("test.instructions.md"), content)
        assert not result.passed

    def test_missing_apply_to(self):
        content = "---\ntitle: test\n---\n\nInstructions without applyTo"
        result = validate_path_instructions(Path("test.instructions.md"), content)
        assert not result.passed
        assert any("applyTo" in e for e in result.errors)

    def test_empty_body(self):
        content = '---\napplyTo: "**/*.ts"\n---\n'
        result = validate_path_instructions(Path("test.instructions.md"), content)
        assert not result.passed

    def test_leading_slash_warns(self):
        content = '---\napplyTo: "/**/*.ts"\n---\n\nSome instructions.'
        result = validate_path_instructions(Path("test.instructions.md"), content)
        assert any("/" in w for w in result.warnings)

    def test_no_wildcards_warns(self):
        content = '---\napplyTo: "src/utils.ts"\n---\n\nSome instructions.'
        result = validate_path_instructions(Path("test.instructions.md"), content)
        assert any("wildcard" in w for w in result.warnings)


# =============================================================================
# Agent Tests
# =============================================================================


class TestAgent:
    def test_valid_agent(self):
        content = (
            "---\nname: security-reviewer\n"
            "description: Reviews code for security vulnerabilities\n---\n\n"
            "You are a security-focused code reviewer."
        )
        result = validate_agent(Path("security-reviewer.agent.md"), content)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_frontmatter(self):
        content = "# No frontmatter agent\n\nJust instructions"
        result = validate_agent(Path("bad.agent.md"), content)
        assert not result.passed

    def test_missing_name(self):
        content = "---\ndescription: test\n---\n\nBody content"
        result = validate_agent(Path("test.agent.md"), content)
        assert not result.passed
        assert any("name" in e for e in result.errors)

    def test_missing_description(self):
        content = "---\nname: test\n---\n\nBody content"
        result = validate_agent(Path("test.agent.md"), content)
        assert not result.passed
        assert any("description" in e for e in result.errors)

    def test_uppercase_name_warns(self):
        content = (
            "---\nname: BadName\ndescription: test\n---\n\n"
            "Body content for the agent."
        )
        result = validate_agent(Path("BadName.agent.md"), content)
        assert result.passed  # warning, not error
        assert any("kebab-case" in w or "lowercase" in w for w in result.warnings)

    def test_empty_body(self):
        content = "---\nname: test\ndescription: test agent\n---\n"
        result = validate_agent(Path("test.agent.md"), content)
        assert not result.passed

    def test_variable_usage_warns(self):
        content = (
            "---\nname: test\ndescription: test agent\n---\n\n"
            "Review ${file} and check ${selection} for issues."
        )
        result = validate_agent(Path("test.agent.md"), content)
        assert any("variable" in w.lower() for w in result.warnings)


# =============================================================================
# Prompt Tests
# =============================================================================


class TestPrompt:
    def test_valid_prompt(self):
        content = (
            "---\nname: refactor\ndescription: Refactor code\n---\n\n"
            "Refactor the following code to improve readability."
        )
        result = validate_prompt(Path("refactor.prompt.md"), content)
        assert result.passed

    def test_prompt_without_frontmatter(self):
        content = "Just a prompt template without frontmatter."
        result = validate_prompt(Path("simple.prompt.md"), content)
        assert result.passed  # frontmatter is optional for prompts

    def test_empty_prompt(self):
        content = ""
        result = validate_prompt(Path("empty.prompt.md"), content)
        assert not result.passed

    def test_valid_variables(self):
        content = (
            "---\nname: test\n---\n\n"
            "Review ${file} at line ${lineNumber} with input ${input:name:default}."
        )
        result = validate_prompt(Path("test.prompt.md"), content)
        assert result.passed

    def test_unknown_variable_warns(self):
        content = (
            "---\nname: test\n---\n\n"
            "Use ${unknownVar} in the prompt."
        )
        result = validate_prompt(Path("test.prompt.md"), content)
        assert any("unknownVar" in w for w in result.warnings)

    def test_invalid_agent_warns(self):
        content = (
            "---\nname: test\nagent: invalid-builtin\n---\n\n"
            "Some prompt content."
        )
        result = validate_prompt(Path("test.prompt.md"), content)
        assert any("agent" in w.lower() for w in result.warnings)


# =============================================================================
# Skill Tests
# =============================================================================


class TestSkill:
    def test_valid_skill(self):
        content = (
            "---\nname: api-generator\n"
            "description: Generates API endpoint boilerplate from OpenAPI specs\n---\n\n"
            "Skill body with enough content to pass the minimum length check."
        )
        result = validate_skill(Path("skills/api-generator/SKILL.md"), content)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_frontmatter(self):
        content = "# No frontmatter\n\nJust skill content"
        result = validate_skill(Path("skills/bad/SKILL.md"), content)
        assert not result.passed

    def test_missing_name(self):
        content = "---\ndescription: test skill description here\n---\n\nBody content"
        result = validate_skill(Path("skills/test/SKILL.md"), content)
        assert not result.passed
        assert any("name" in e for e in result.errors)

    def test_missing_description(self):
        content = "---\nname: test\n---\n\nBody content"
        result = validate_skill(Path("skills/test/SKILL.md"), content)
        assert not result.passed
        assert any("description" in e for e in result.errors)

    def test_short_description_warns(self):
        content = "---\nname: test\ndescription: Short\n---\n\nBody content here."
        result = validate_skill(Path("skills/test/SKILL.md"), content)
        assert result.passed  # warning, not error
        assert any("short" in w for w in result.warnings)

    def test_long_description_errors(self):
        long_desc = "x" * 1025
        content = f"---\nname: test\ndescription: {long_desc}\n---\n\nBody"
        result = validate_skill(Path("skills/test/SKILL.md"), content)
        assert not result.passed

    def test_empty_body(self):
        content = "---\nname: test\ndescription: A valid description for testing\n---\n"
        result = validate_skill(Path("skills/test/SKILL.md"), content)
        assert not result.passed

    def test_long_name_errors(self):
        long_name = "a" * 65
        content = (
            f"---\nname: {long_name}\n"
            "description: A valid description\n---\n\n"
            "Body content."
        )
        result = validate_skill(Path(f"skills/{long_name}/SKILL.md"), content)
        assert not result.passed
        assert any("64" in e for e in result.errors)

    def test_non_kebab_name_warns(self):
        content = (
            "---\nname: BadName\n"
            "description: A valid description for testing\n---\n\n"
            "Body content here."
        )
        result = validate_skill(Path("skills/BadName/SKILL.md"), content)
        assert any("kebab-case" in w or "lowercase" in w for w in result.warnings)
