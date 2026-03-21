# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "pytest",
#     "rich",
# ]
# ///
"""
Tests for the Claude Code plugin validator.

Validates that the validator itself works correctly by testing against
synthetic plugin structures and the live skilltest plugin.

Run with:
    uv run pytest tests/unit/test_validate.py -v
"""

import json
import sys
import tempfile
from pathlib import Path

import pytest

# Add scripts dir to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "skills" / "test-framework" / "scripts"))
from validate import (
    parse_frontmatter,
    validate_plugin_json,
    validate_mcp_json,
    validate_claude_md,
    validate_agent_file,
    validate_command_file,
    validate_skill,
    validate_cross_references,
    validate_orphans,
    run_full_validation,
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

    def test_multiline_description(self):
        content = "---\nname: test\ndescription: |\n  Line one\n  Line two\n---\nBody"
        fm, body = parse_frontmatter(content)
        assert fm is not None
        assert "Line one" in fm["description"]
        assert "Line two" in fm["description"]

    def test_quoted_values(self):
        content = '---\nname: "my-skill"\ndescription: \'A skill\'\n---\nBody'
        fm, body = parse_frontmatter(content)
        assert fm["name"] == "my-skill"
        assert fm["description"] == "A skill"

    def test_empty_body(self):
        content = "---\nname: test\n---\n"
        fm, body = parse_frontmatter(content)
        assert fm is not None
        assert body == ""


# =============================================================================
# Plugin JSON Tests (synthetic)
# =============================================================================

class TestPluginJson:
    def test_missing_plugin_json(self, tmp_path):
        result = validate_plugin_json(tmp_path)
        assert not result.passed

    def test_valid_plugin_json(self, tmp_path):
        plugin_dir = tmp_path / ".claude-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "plugin.json").write_text(json.dumps({
            "name": "test-plugin",
            "description": "A test plugin",
            "version": "1.0.0",
            "license": "MIT",
            "author": {"name": "Test Author"},
        }))
        result = validate_plugin_json(tmp_path)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_required_fields(self, tmp_path):
        plugin_dir = tmp_path / ".claude-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "plugin.json").write_text(json.dumps({"name": "test"}))
        result = validate_plugin_json(tmp_path)
        assert not result.passed
        assert any("description" in e for e in result.errors)
        assert any("version" in e for e in result.errors)

    def test_invalid_version(self, tmp_path):
        plugin_dir = tmp_path / ".claude-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "plugin.json").write_text(json.dumps({
            "name": "test", "description": "test", "version": "bad",
        }))
        result = validate_plugin_json(tmp_path)
        assert not result.passed

    def test_agent_path_validation(self, tmp_path):
        plugin_dir = tmp_path / ".claude-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "plugin.json").write_text(json.dumps({
            "name": "test", "description": "test", "version": "1.0.0",
            "agents": ["./agents/nonexistent.md"],
        }))
        result = validate_plugin_json(tmp_path)
        assert not result.passed
        assert any("nonexistent" in e for e in result.errors)


# =============================================================================
# MCP JSON Tests
# =============================================================================

class TestMcpJson:
    def test_missing_mcp_json(self, tmp_path):
        result = validate_mcp_json(tmp_path)
        assert result.passed  # optional
        assert len(result.warnings) > 0

    def test_valid_mcp_json(self, tmp_path):
        (tmp_path / ".mcp.json").write_text(json.dumps({
            "mcpServers": {
                "my-server": {"command": "python", "args": ["server.py"]},
            }
        }))
        result = validate_mcp_json(tmp_path)
        assert result.passed

    def test_server_missing_command(self, tmp_path):
        (tmp_path / ".mcp.json").write_text(json.dumps({
            "mcpServers": {"broken": {"args": ["server.py"]}}
        }))
        result = validate_mcp_json(tmp_path)
        assert not result.passed


# =============================================================================
# CLAUDE.md Tests
# =============================================================================

class TestClaudeMd:
    def test_missing_claude_md(self, tmp_path):
        result = validate_claude_md(tmp_path)
        assert result.passed  # optional
        assert len(result.warnings) > 0

    def test_valid_claude_md(self, tmp_path):
        (tmp_path / "CLAUDE.md").write_text("# Project Instructions\n\n" + "x" * 100)
        result = validate_claude_md(tmp_path)
        assert result.passed


# =============================================================================
# Agent File Tests
# =============================================================================

class TestAgentFile:
    def test_valid_agent(self, tmp_path):
        agent = tmp_path / "agents" / "test-agent.md"
        agent.parent.mkdir(parents=True)
        agent.write_text(
            "---\nname: test-agent\ndescription: A test agent\n---\n\n"
            + "Agent body content with enough text to pass validation checks."
        )
        result = validate_agent_file(agent, tmp_path)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_frontmatter(self, tmp_path):
        agent = tmp_path / "agents" / "bad.md"
        agent.parent.mkdir(parents=True)
        agent.write_text("# No frontmatter\n\nJust content")
        result = validate_agent_file(agent, tmp_path)
        assert not result.passed

    def test_uppercase_name(self, tmp_path):
        agent = tmp_path / "agents" / "Bad-Agent.md"
        agent.parent.mkdir(parents=True)
        agent.write_text("---\nname: Bad-Agent\ndescription: test\n---\nBody content")
        result = validate_agent_file(agent, tmp_path)
        assert not result.passed


# =============================================================================
# Command File Tests
# =============================================================================

class TestCommandFile:
    def test_valid_command(self, tmp_path):
        cmd = tmp_path / "commands" / "test.md"
        cmd.parent.mkdir(parents=True)
        cmd.write_text("---\ndescription: A test command\n---\n\nDo something.\n$ARGUMENTS")
        result = validate_command_file(cmd, tmp_path)
        assert result.passed

    def test_empty_command(self, tmp_path):
        cmd = tmp_path / "commands" / "empty.md"
        cmd.parent.mkdir(parents=True)
        cmd.write_text("")
        result = validate_command_file(cmd, tmp_path)
        assert not result.passed


# =============================================================================
# Skill Tests
# =============================================================================

class TestSkill:
    def test_valid_skill(self, tmp_path):
        skill_dir = tmp_path / "skills" / "test-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: test-skill\n"
            "description: A test skill for validating things correctly\n---\n\n"
            "Skill body content with enough text to pass the minimum length check."
        )
        result = validate_skill(skill_dir, tmp_path)
        assert result.passed, f"Errors: {result.errors}"

    def test_missing_skill_md(self, tmp_path):
        skill_dir = tmp_path / "skills" / "empty-skill"
        skill_dir.mkdir(parents=True)
        result = validate_skill(skill_dir, tmp_path)
        assert not result.passed

    def test_name_mismatch(self, tmp_path):
        skill_dir = tmp_path / "skills" / "actual-name"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: wrong-name\n"
            "description: A test skill with mismatched name\n---\n\n"
            "Body content for the skill."
        )
        result = validate_skill(skill_dir, tmp_path)
        assert result.passed  # warning, not error
        assert any("doesn't match" in w for w in result.warnings)

    def test_short_description(self, tmp_path):
        skill_dir = tmp_path / "skills" / "short"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: short\ndescription: Too short\n---\n\nBody."
        )
        result = validate_skill(skill_dir, tmp_path)
        assert result.passed  # warning, not error
        assert any("very short" in w for w in result.warnings)


# =============================================================================
# Cross-Reference Tests
# =============================================================================

class TestCrossReferences:
    def test_no_name_collisions(self, tmp_path):
        # Create agent and skill with same name
        agents_dir = tmp_path / "agents"
        agents_dir.mkdir()
        (agents_dir / "overlap.md").write_text(
            "---\nname: overlap\ndescription: agent\n---\nBody"
        )

        skills_dir = tmp_path / "skills" / "overlap"
        skills_dir.mkdir(parents=True)
        (skills_dir / "SKILL.md").write_text(
            "---\nname: overlap\ndescription: same name as an agent\n---\nBody"
        )

        result = validate_cross_references(tmp_path)
        assert any("overlap" in w for w in result.warnings)


# =============================================================================
# Orphan Detection Tests
# =============================================================================

class TestOrphans:
    def test_agents_md_warning(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text("# Routing")
        result = validate_orphans(tmp_path)
        assert any("AGENTS.md" in w for w in result.warnings)

    def test_skill_dir_without_skill_md(self, tmp_path):
        skill_dir = tmp_path / "skills" / "orphan"
        skill_dir.mkdir(parents=True)
        (skill_dir / "some-file.txt").write_text("stale")
        result = validate_orphans(tmp_path)
        assert any("orphan" in w for w in result.warnings)


# =============================================================================
# Full Validation (synthetic plugin)
# =============================================================================

class TestFullValidation:
    def test_minimal_valid_plugin(self, tmp_path):
        # Create minimal valid plugin
        plugin_dir = tmp_path / ".claude-plugin"
        plugin_dir.mkdir()
        (plugin_dir / "plugin.json").write_text(json.dumps({
            "name": "test", "description": "test", "version": "1.0.0",
        }))

        skills_dir = tmp_path / "skills" / "hello"
        skills_dir.mkdir(parents=True)
        (skills_dir / "SKILL.md").write_text(
            "---\nname: hello\n"
            "description: A greeting skill for saying hello to users\n---\n\n"
            "Skill body with enough content to pass length checks."
        )

        results = run_full_validation(tmp_path)
        errors = []
        for r in results:
            for e in r.errors:
                errors.append(f"{r.target}: {e}")
        assert not errors, f"Validation failed:\n" + "\n".join(errors)
