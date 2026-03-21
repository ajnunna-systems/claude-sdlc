# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "rich",
# ]
# ///
"""
Skill Test Runner — Three-layer testing for a single skill.

Runs all available tests for a skill in order:
  Layer 1: Structure validation (fast, always runs)
  Layer 2: Trigger accuracy (medium, runs if trigger-evals.json exists)
  Layer 3: Session scenarios (slow, runs if matching scenarios exist)

Usage:
    # Test a specific skill (all layers)
    uv run test_skill.py my-skill --root /path/to/plugin

    # Structure only (fast)
    uv run test_skill.py my-skill --layer 1

    # Test all skills (layer 1 only — fast)
    uv run test_skill.py --all

    # List what tests exist for each skill
    uv run test_skill.py --inventory
"""

import json
import subprocess
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()

SCRIPT_DIR = Path(__file__).parent


def run_layer1(skill_name: str, plugin_root: Path) -> dict:
    """Layer 1: Structure validation."""
    skill_dir = plugin_root / "skills" / skill_name
    result = {"layer": 1, "name": "structure", "skill": skill_name}

    cmd = [
        sys.executable, str(SCRIPT_DIR / "validate.py"),
        "--root", str(plugin_root),
        str(skill_dir.relative_to(plugin_root)), "--json",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(proc.stdout)
        results = data.get("results", [])
        errors = sum(len(r.get("errors", [])) for r in results)
        warnings = sum(len(r.get("warnings", [])) for r in results)
        result["passed"] = errors == 0
        result["errors"] = errors
        result["warnings"] = warnings
        result["details"] = data
    except Exception as e:
        result["passed"] = False
        result["errors"] = 1
        result["warnings"] = 0
        result["error"] = str(e)

    return result


def run_layer2(skill_name: str, plugin_root: Path) -> dict:
    """Layer 2: Trigger accuracy (dry-run validates eval set structure)."""
    eval_file = plugin_root / "tests" / "evals" / "triggers" / f"{skill_name}.json"
    skill_dir = plugin_root / "skills" / skill_name
    result = {"layer": 2, "name": "triggers", "skill": skill_name}

    if not eval_file.exists():
        result["skipped"] = True
        result["reason"] = "No trigger-evals.json"
        return result

    cmd = [
        sys.executable, str(SCRIPT_DIR / "run_trigger_eval.py"),
        "--eval-set", str(eval_file),
        "--skill-path", str(skill_dir),
        "--root", str(plugin_root),
        "--dry-run",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        result["passed"] = proc.returncode == 0
        result["eval_count"] = 0

        data = json.loads(eval_file.read_text())
        evals = data if isinstance(data, list) else data.get("evals", [])
        positives = sum(1 for e in evals if e.get("should_trigger"))
        negatives = sum(1 for e in evals if not e.get("should_trigger"))
        result["eval_count"] = len(evals)
        result["positives"] = positives
        result["negatives"] = negatives

        result["warnings"] = 0
        if positives < 4:
            result["warnings"] += 1
        if negatives < 4:
            result["warnings"] += 1
        if any(len(e.get("query", "")) < 20 for e in evals):
            result["warnings"] += 1

        result["errors"] = 0

    except Exception as e:
        result["passed"] = False
        result["error"] = str(e)

    return result


def run_layer3(skill_name: str, plugin_root: Path) -> dict:
    """Layer 3: Session scenarios."""
    result = {"layer": 3, "name": "session", "skill": skill_name}
    scenarios_dir = plugin_root / "tests" / "evals" / "scenarios"

    scenarios = []
    if scenarios_dir.is_dir():
        for f in scenarios_dir.glob("*.json"):
            if skill_name in f.stem:
                scenarios.append(f)

    if not scenarios:
        result["skipped"] = True
        result["reason"] = "No matching scenarios"
        return result

    result["scenarios"] = []
    all_passed = True

    for scenario_path in scenarios:
        cmd = [
            sys.executable, str(SCRIPT_DIR / "session_test.py"),
            "--scenario", str(scenario_path),
            "--root", str(plugin_root),
            "--json",
            "--timeout-response", "90",
            "--timeout-ready", "30",
        ]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=600,
            )
            data = json.loads(proc.stdout)
            summary = data.get("summary", {})
            scenario_result = {
                "file": scenario_path.name,
                "passed": summary.get("failed", 1) == 0,
                "steps_passed": summary.get("passed", 0),
                "steps_total": summary.get("total_steps", 0),
                "duration": data.get("duration_seconds", 0),
            }
            if not scenario_result["passed"]:
                all_passed = False
                scenario_result["failures"] = [
                    {
                        "step": s["name"],
                        "prompt": s["prompt"],
                        "failed_assertions": [
                            a for a in s.get("assertions", []) if not a["passed"]
                        ],
                    }
                    for s in data.get("steps", [])
                    if not s["passed"]
                ]
            result["scenarios"].append(scenario_result)
        except subprocess.TimeoutExpired:
            result["scenarios"].append({
                "file": scenario_path.name,
                "passed": False,
                "error": "Timeout (600s)",
            })
            all_passed = False
        except Exception as e:
            result["scenarios"].append({
                "file": scenario_path.name,
                "passed": False,
                "error": str(e),
            })
            all_passed = False

    result["passed"] = all_passed
    return result


def get_inventory(plugin_root: Path) -> list[dict]:
    """Get test inventory for all skills and agents."""
    skills_dir = plugin_root / "skills"
    agents_dir = plugin_root / "agents"
    triggers_dir = plugin_root / "tests" / "evals" / "triggers"
    scenarios_dir = plugin_root / "tests" / "evals" / "scenarios"
    inventory = []

    # Discover skills (directories with SKILL.md)
    if skills_dir.is_dir():
        for skill_dir in sorted(skills_dir.iterdir()):
            if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").exists():
                continue

            name = skill_dir.name
            has_triggers = (triggers_dir / f"{name}.json").exists()

            scenarios = []
            if scenarios_dir.is_dir():
                scenarios = [f.name for f in scenarios_dir.glob(f"*{name}*.json")]

            trigger_count = 0
            if has_triggers:
                data = json.loads((triggers_dir / f"{name}.json").read_text())
                evals = data if isinstance(data, list) else data.get("evals", [])
                trigger_count = len(evals)

            inventory.append({
                "skill": name,
                "type": "skill",
                "layer1": True,
                "layer2": has_triggers,
                "layer2_count": trigger_count,
                "layer3": len(scenarios) > 0,
                "layer3_scenarios": scenarios,
            })

    # Discover agents (.md files in agents/)
    if agents_dir.is_dir():
        for agent_file in sorted(agents_dir.glob("*.md")):
            name = agent_file.stem
            has_triggers = (triggers_dir / f"{name}.json").exists()

            scenarios = []
            if scenarios_dir.is_dir():
                scenarios = [f.name for f in scenarios_dir.glob(f"*{name}*.json")]

            trigger_count = 0
            if has_triggers:
                data = json.loads((triggers_dir / f"{name}.json").read_text())
                evals = data if isinstance(data, list) else data.get("evals", [])
                trigger_count = len(evals)

            inventory.append({
                "skill": name,
                "type": "agent",
                "layer1": True,
                "layer2": has_triggers,
                "layer2_count": trigger_count,
                "layer3": len(scenarios) > 0,
                "layer3_scenarios": scenarios,
            })

    return inventory


def display_inventory(inventory: list[dict]):
    """Display test inventory."""
    table = Table(title="Test Inventory")
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="dim")
    table.add_column("L1 Structure", justify="center")
    table.add_column("L2 Triggers", justify="center")
    table.add_column("L3 Sessions", justify="center")

    for item in inventory:
        l1 = "[green]yes[/green]"
        l2 = f"[green]{item['layer2_count']}[/green]" if item["layer2"] else "[dim]--[/dim]"
        l3 = f"[green]{len(item['layer3_scenarios'])}[/green]" if item["layer3"] else "[dim]--[/dim]"
        item_type = item.get("type", "skill")
        table.add_row(item["skill"], item_type, l1, l2, l3)

    console.print(table)

    total = len(inventory)
    skills = sum(1 for i in inventory if i.get("type") == "skill")
    agents = sum(1 for i in inventory if i.get("type") == "agent")
    with_triggers = sum(1 for i in inventory if i["layer2"])
    with_sessions = sum(1 for i in inventory if i["layer3"])
    parts = []
    if skills:
        parts.append(f"{skills} skills")
    if agents:
        parts.append(f"{agents} agents")
    console.print(
        f"\n{' + '.join(parts)} ({total} total) | "
        f"{with_triggers} with trigger evals | "
        f"{with_sessions} with session scenarios"
    )


def display_results(results: list[dict]):
    """Display test results."""
    table = Table(title="Skill Test Results")
    table.add_column("Layer", justify="center", width=8)
    table.add_column("Test", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Details")

    for r in results:
        if r.get("skipped"):
            table.add_row(
                f"L{r['layer']}", r["name"],
                "[dim]SKIP[/dim]", r.get("reason", "")
            )
            continue

        status = "[green]PASS[/green]" if r.get("passed") else "[red]FAIL[/red]"

        if r["layer"] == 1:
            detail = f"{r.get('errors', 0)} errors, {r.get('warnings', 0)} warnings"
        elif r["layer"] == 2:
            detail = f"{r.get('eval_count', 0)} queries ({r.get('positives', 0)}+/{r.get('negatives', 0)}-)"
        elif r["layer"] == 3:
            scenarios = r.get("scenarios", [])
            if scenarios:
                total_steps = sum(s.get("steps_total", 0) for s in scenarios)
                passed_steps = sum(s.get("steps_passed", 0) for s in scenarios)
                duration = sum(s.get("duration", 0) for s in scenarios)
                detail = f"{passed_steps}/{total_steps} steps, {duration:.0f}s"
            else:
                detail = r.get("error", "unknown")
        else:
            detail = ""

        table.add_row(f"L{r['layer']}", r["name"], status, detail)

    console.print(table)

    ran = [r for r in results if not r.get("skipped")]
    passed = sum(1 for r in ran if r.get("passed"))
    console.print(f"\n[bold]Overall:[/bold] {passed}/{len(ran)} layers passed")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Three-layer skill test runner")
    parser.add_argument("skill", nargs="?", help="Skill name to test")
    parser.add_argument("--root", default=".", help="Plugin root directory (default: cwd)")
    parser.add_argument("--layer", type=int, choices=[1, 2, 3], help="Run only this layer")
    parser.add_argument("--all", action="store_true", help="Test all skills (layer 1 only)")
    parser.add_argument("--inventory", action="store_true", help="Show test inventory")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    plugin_root = Path(args.root).resolve()

    if args.inventory:
        inv = get_inventory(plugin_root)
        if args.json:
            console.print_json(json.dumps(inv, indent=2))
        else:
            display_inventory(inv)
        raise SystemExit(0)

    if args.all:
        skills_dir = plugin_root / "skills"
        results = []
        if skills_dir.is_dir():
            for skill_dir in sorted(skills_dir.iterdir()):
                if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                    results.append(run_layer1(skill_dir.name, plugin_root))

        if args.json:
            console.print_json(json.dumps(results, indent=2))
        else:
            table = Table(title="All Skills — Structure Validation")
            table.add_column("Skill", style="cyan")
            table.add_column("Status", justify="center")
            table.add_column("Errors", justify="right", style="red")
            table.add_column("Warnings", justify="right", style="yellow")
            for r in results:
                status = "[green]PASS[/green]" if r["passed"] else "[red]FAIL[/red]"
                table.add_row(r["skill"], status, str(r.get("errors", 0)), str(r.get("warnings", 0)))
            console.print(table)
            passed = sum(1 for r in results if r["passed"])
            console.print(f"\n{passed}/{len(results)} skills passed structure validation")
        raise SystemExit(0 if all(r["passed"] for r in results) else 1)

    if not args.skill:
        parser.error("Provide a skill name, --all, or --inventory")

    skill_dir = plugin_root / "skills" / args.skill
    if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").exists():
        console.print(f"[red]Error:[/red] Skill '{args.skill}' not found at {skill_dir}")
        raise SystemExit(1)

    results = []
    layers = [args.layer] if args.layer else [1, 2, 3]

    for layer in layers:
        if layer == 1:
            results.append(run_layer1(args.skill, plugin_root))
        elif layer == 2:
            results.append(run_layer2(args.skill, plugin_root))
        elif layer == 3:
            results.append(run_layer3(args.skill, plugin_root))

    if args.json:
        console.print_json(json.dumps(results, indent=2))
    else:
        display_results(results)

    ran = [r for r in results if not r.get("skipped")]
    all_passed = all(r.get("passed") for r in ran)
    raise SystemExit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
