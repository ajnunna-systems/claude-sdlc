# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "rich",
# ]
# ///
"""
Skill Trigger Evaluation

Tests whether skill descriptions cause Claude Code to activate for the right
prompts. Measures precision, recall, and accuracy of skill auto-triggering.

Usage:
    # Test a single skill's trigger accuracy
    uv run run_trigger_eval.py \
        --eval-set tests/evals/triggers/my-skill.json \
        --skill-path skills/my-skill \
        --root /path/to/plugin

    # Multiple runs per query for reliability
    uv run run_trigger_eval.py \
        --eval-set tests/evals/triggers/my-skill.json \
        --skill-path skills/my-skill \
        --runs-per-query 3

    # Dry run (validate eval set without running CLI)
    uv run run_trigger_eval.py \
        --eval-set tests/evals/triggers/my-skill.json \
        --skill-path skills/my-skill \
        --dry-run
"""

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()


def parse_skill_md(skill_path: Path) -> tuple[str, str, str]:
    """Parse a SKILL.md or agent .md file, returning (name, description, full_content).

    Accepts either:
    - A directory containing SKILL.md (skill)
    - A .md file directly (agent)
    """
    if skill_path.is_file():
        md_file = skill_path
    elif (skill_path / "SKILL.md").exists():
        md_file = skill_path / "SKILL.md"
    else:
        raise ValueError(f"No SKILL.md found at {skill_path} and path is not a .md file")
    content = md_file.read_text()
    lines = content.split("\n")

    if lines[0].strip() != "---":
        raise ValueError("SKILL.md missing frontmatter")

    end_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        raise ValueError("SKILL.md missing closing frontmatter")

    name = ""
    description = ""
    frontmatter_lines = lines[1:end_idx]
    i = 0
    while i < len(frontmatter_lines):
        line = frontmatter_lines[i]
        if line.startswith("name:"):
            name = line[len("name:"):].strip().strip('"').strip("'")
        elif line.startswith("description:"):
            value = line[len("description:"):].strip()
            if value in (">", "|", ">-", "|-"):
                continuation_lines: list[str] = []
                i += 1
                while i < len(frontmatter_lines) and (
                    frontmatter_lines[i].startswith("  ")
                    or frontmatter_lines[i].startswith("\t")
                ):
                    continuation_lines.append(frontmatter_lines[i].strip())
                    i += 1
                description = " ".join(continuation_lines)
                continue
            else:
                description = value.strip('"').strip("'")
        i += 1

    return name, description, content


def run_single_query_claude(
    query: str,
    skill_name: str,
    skill_description: str,
    timeout: int,
    plugin_root: str,
) -> bool:
    """Run a single query using claude -p and detect if the skill was triggered.

    Uses `claude -p` with stream-json output to detect skill invocation.
    """
    cmd = [
        "claude",
        "-p", query,
        "--output-format", "stream-json",
        "--verbose",
    ]

    env = {k: v for k, v in os.environ.items()}

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=plugin_root,
            env=env,
        )

        output = result.stdout + result.stderr

        # Check if the skill was referenced in the output
        if skill_name in output:
            for line in output.split("\n"):
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                    # Check for Skill tool use
                    if event.get("type") == "assistant":
                        for content_item in event.get("message", {}).get("content", []):
                            if content_item.get("type") == "tool_use":
                                tool_input = content_item.get("input", {})
                                if skill_name in str(tool_input):
                                    return True
                except json.JSONDecodeError:
                    continue

            # Fallback: check raw output for skill name in tool use context
            return f"/{skill_name}" in output or f"Skill.*{skill_name}" in output

        return False

    except subprocess.TimeoutExpired:
        return False
    except Exception:
        return False


def run_eval(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    plugin_root: str,
    num_workers: int,
    timeout: int,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
) -> dict:
    """Run the full eval set and return results."""
    results = []

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        future_to_info = {}
        for item in eval_set:
            for run_idx in range(runs_per_query):
                future = executor.submit(
                    run_single_query_claude,
                    item["query"], skill_name, description, timeout, plugin_root,
                )
                future_to_info[future] = (item, run_idx)

        query_triggers: dict[str, list[bool]] = {}
        query_items: dict[str, dict] = {}
        for future in as_completed(future_to_info):
            item, _ = future_to_info[future]
            query = item["query"]
            query_items[query] = item
            if query not in query_triggers:
                query_triggers[query] = []
            try:
                query_triggers[query].append(future.result())
            except Exception as e:
                print(f"Warning: query failed: {e}", file=sys.stderr)
                query_triggers[query].append(False)

    for query, triggers in query_triggers.items():
        item = query_items[query]
        trigger_rate = sum(triggers) / len(triggers)
        should_trigger = item["should_trigger"]
        if should_trigger:
            did_pass = trigger_rate >= trigger_threshold
        else:
            did_pass = trigger_rate < trigger_threshold
        results.append({
            "query": query,
            "should_trigger": should_trigger,
            "trigger_rate": trigger_rate,
            "triggers": sum(triggers),
            "runs": len(triggers),
            "pass": did_pass,
        })

    passed = sum(1 for r in results if r["pass"])
    total = len(results)

    # Calculate precision/recall
    pos = [r for r in results if r["should_trigger"]]
    neg = [r for r in results if not r["should_trigger"]]
    tp = sum(1 for r in pos if r["trigger_rate"] >= trigger_threshold)
    fn = sum(1 for r in pos if r["trigger_rate"] < trigger_threshold)
    fp = sum(1 for r in neg if r["trigger_rate"] >= trigger_threshold)
    tn = sum(1 for r in neg if r["trigger_rate"] < trigger_threshold)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    accuracy = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0

    return {
        "skill_name": skill_name,
        "description": description,
        "results": results,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "accuracy": round(accuracy, 3),
        },
    }


def validate_eval_set(eval_set: list[dict]) -> list[str]:
    """Validate an eval set for common issues."""
    issues = []

    if len(eval_set) < 4:
        issues.append(f"Only {len(eval_set)} queries — recommend at least 8 (4 positive, 4 negative)")

    positives = [e for e in eval_set if e.get("should_trigger")]
    negatives = [e for e in eval_set if not e.get("should_trigger")]

    if not positives:
        issues.append("No should_trigger=true queries")
    if not negatives:
        issues.append("No should_trigger=false queries")

    for e in eval_set:
        if "query" not in e:
            issues.append(f"Entry missing 'query' field: {e}")
        if "should_trigger" not in e:
            issues.append(f"Entry missing 'should_trigger' field: {e.get('query', '?')[:50]}")
        if len(e.get("query", "")) < 10:
            issues.append(f"Query too short (should be realistic): {e.get('query', '')}")

    return issues


def display_results(output: dict, verbose: bool = False):
    """Display eval results as a rich table."""
    summary = output["summary"]

    table = Table(title=f"Trigger Eval: {output['skill_name']}")
    table.add_column("Status", justify="center", width=6)
    table.add_column("Expected", justify="center", width=9)
    table.add_column("Rate", justify="right", width=6)
    table.add_column("Query", max_width=70)

    for r in output["results"]:
        status = "[green]PASS[/green]" if r["pass"] else "[red]FAIL[/red]"
        expected = "[green]trigger[/green]" if r["should_trigger"] else "[dim]skip[/dim]"
        rate = f"{r['triggers']}/{r['runs']}"
        table.add_row(status, expected, rate, r["query"][:70])

    console.print(table)
    console.print()
    console.print(
        f"[bold]Results:[/bold] {summary['passed']}/{summary['total']} passed  "
        f"Precision={summary['precision']:.0%}  "
        f"Recall={summary['recall']:.0%}  "
        f"Accuracy={summary['accuracy']:.0%}"
    )


def main():
    parser = argparse.ArgumentParser(description="Run trigger evaluation for a skill")
    parser.add_argument("--eval-set", required=True, help="Path to trigger-evals.json")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--root", default=".", help="Plugin root directory (default: cwd)")
    parser.add_argument("--num-workers", type=int, default=5, help="Parallel workers")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per query (seconds)")
    parser.add_argument("--runs-per-query", type=int, default=1, help="Runs per query (3 for reliability)")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold")
    parser.add_argument("--dry-run", action="store_true", help="Validate eval set without running")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args()

    plugin_root = Path(args.root).resolve()

    # Load eval set
    eval_path = Path(args.eval_set)
    if not eval_path.is_absolute():
        eval_path = plugin_root / eval_path
    if not eval_path.exists():
        console.print(f"[red]Error:[/red] {eval_path} not found")
        raise SystemExit(1)

    data = json.loads(eval_path.read_text())
    eval_set = data if isinstance(data, list) else data.get("evals", [])

    # Load skill
    skill_path = Path(args.skill_path)
    if not skill_path.is_absolute():
        skill_path = plugin_root / skill_path
    if not skill_path.is_file() and not (skill_path / "SKILL.md").exists():
        console.print(f"[red]Error:[/red] No SKILL.md at {skill_path} (and not a .md file)")
        raise SystemExit(1)

    name, description, _ = parse_skill_md(skill_path)

    # Validate eval set
    issues = validate_eval_set(eval_set)
    if issues:
        console.print("[yellow]Eval set issues:[/yellow]")
        for issue in issues:
            console.print(f"  [yellow]WARN:[/yellow] {issue}")
        console.print()

    if args.dry_run:
        console.print(f"[bold]Skill:[/bold] {name}")
        console.print(f"[bold]Description:[/bold] {description[:100]}...")
        console.print(f"[bold]Queries:[/bold] {len(eval_set)} ({sum(1 for e in eval_set if e.get('should_trigger'))} positive, {sum(1 for e in eval_set if not e.get('should_trigger'))} negative)")
        if not issues:
            console.print("[green]Eval set looks good.[/green]")
        raise SystemExit(0)

    # Verify claude is available
    try:
        subprocess.run(["claude", "--version"], capture_output=True, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        console.print("[red]Error:[/red] claude CLI not found")
        raise SystemExit(1)

    if args.verbose:
        console.print(f"[blue]Running trigger eval for {name}...[/blue]")

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        plugin_root=str(plugin_root),
        num_workers=args.num_workers,
        timeout=args.timeout,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
    )

    if args.json:
        console.print_json(json.dumps(output, indent=2))
    else:
        display_results(output, args.verbose)

    all_passed = output["summary"]["failed"] == 0
    raise SystemExit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
