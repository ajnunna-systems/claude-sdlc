# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "rich",
# ]
# ///
"""
Session Tester — Multi-prompt testing via tmux.

Launches a Claude Code session in a tmux pane, sends a sequence of prompts,
captures output after each, and checks for expected patterns.

This tests things single-shot can't: multi-turn context, agent delegation
chains, routing accuracy across a session, and skill interaction flows.

Usage:
    # Run a test scenario
    uv run session_test.py \
        --scenario tests/evals/scenarios/routing-basic.json

    # Dry run — show what would happen
    uv run session_test.py \
        --scenario tests/evals/scenarios/routing-basic.json \
        --dry-run
"""

import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Tmux session naming
SESSION_PREFIX = "skilltest"


# =============================================================================
# Tmux Helpers
# =============================================================================

def tmux_cmd(*args: str, capture: bool = True) -> str:
    """Run a tmux command and return output."""
    cmd = ["tmux"] + list(args)
    result = subprocess.run(cmd, capture_output=capture, text=True, timeout=10)
    if result.returncode != 0 and capture:
        raise RuntimeError(f"tmux failed: {result.stderr.strip()}")
    return result.stdout.strip() if capture else ""


def validate_prompts_readonly(steps: list[dict]) -> list[str]:
    """Check that scenario prompts are read-only (questions, not actions).

    Integration tests run with --dangerously-skip-permissions so prompts
    must NOT request destructive or write operations.
    """
    action_patterns = [
        (r"^(create|make|add|write|delete|remove|drop|push|deploy|install)\s", "starts with action verb"),
        (r"\b(run|execute|deploy|build)\s+(the|a|my|all|this)\b", "execution command"),
        (r"\bgit\s+(push|commit|reset|checkout|rebase)\b", "git write command"),
        (r"\b(send|ship|submit)\s+(it|this|the|my)\b", "ship/send command"),
    ]
    issues = []
    for step in steps:
        prompt = step.get("prompt", "").lower()
        for pattern, label in action_patterns:
            if re.search(pattern, prompt):
                issues.append(
                    f"Step '{step.get('name', '?')}': prompt contains {label} "
                    f"— integration tests must be read-only. "
                    f"Prompt: {step['prompt'][:60]}"
                )
                break
    return issues


def create_session(session_name: str, cwd: str, skip_permissions: bool = False) -> None:
    """Create a new tmux session running Claude Code."""
    tmux_cmd(
        "new-session", "-d",
        "-s", session_name,
        "-x", "200", "-y", "50",
    )
    cli_cmd = "claude"
    if skip_permissions:
        cli_cmd = "claude --dangerously-skip-permissions"
    tmux_cmd("send-keys", "-t", session_name, f"cd {cwd} && {cli_cmd}", "Enter")


def wake_pane(session_name: str) -> None:
    """Wake a detached tmux pane by triggering SIGWINCH via resize."""
    try:
        tmux_cmd("resize-window", "-t", session_name, "-x", "201", capture=False)
        time.sleep(0.05)
        tmux_cmd("resize-window", "-t", session_name, "-x", "200", capture=False)
    except (RuntimeError, subprocess.TimeoutExpired):
        pass


def send_prompt(session_name: str, prompt: str) -> None:
    """Send a prompt to the session and submit it."""
    debounce_ms = 200 + (len(prompt) // 1024) * 100
    debounce_ms = min(debounce_ms, 1500)

    chunk_size = 512
    for i in range(0, len(prompt), chunk_size):
        chunk = prompt[i:i + chunk_size]
        tmux_cmd("send-keys", "-t", session_name, "-l", chunk)
        if i + chunk_size < len(prompt):
            time.sleep(0.01)

    time.sleep(debounce_ms / 1000.0)
    tmux_cmd("send-keys", "-t", session_name, "Enter")

    time.sleep(0.1)
    wake_pane(session_name)


def capture_pane(session_name: str, history: int = 2000) -> str:
    """Capture the current pane content including scrollback."""
    return tmux_cmd("capture-pane", "-t", session_name, "-p", "-S", f"-{history}")


def kill_session(session_name: str) -> None:
    """Kill a tmux session."""
    try:
        tmux_cmd("kill-session", "-t", session_name)
    except (RuntimeError, subprocess.TimeoutExpired):
        pass


# =============================================================================
# Wait Strategies
# =============================================================================

def get_pane_command(session_name: str) -> str:
    """Get the current foreground command running in the tmux pane."""
    try:
        return tmux_cmd("display-message", "-t", session_name, "-p", "#{pane_current_command}")
    except RuntimeError:
        return ""


def wait_for_cli_process(session_name: str, timeout: int = 30) -> bool:
    """Wait until the claude process is the foreground command."""
    start = time.time()
    while time.time() - start < timeout:
        cmd = get_pane_command(session_name)
        if "claude" in cmd or "node" in cmd:
            return True
        time.sleep(0.5)
    return False


def wait_for_ready(
    session_name: str,
    ready_pattern: str,
    timeout: int = 60,
    poll_interval: float = 1.0,
) -> bool:
    """Wait until Claude Code is fully loaded and ready for input."""
    start = time.time()

    # Phase 1: Wait for CLI process to start
    remaining = timeout - (time.time() - start)
    wait_for_cli_process(session_name, timeout=min(int(remaining), 15))

    # Phase 2: Wait for Claude Code ready signals
    while time.time() - start < timeout:
        output = capture_pane(session_name)
        if "Welcome" in output or re.search(ready_pattern, output):
            time.sleep(0.5)
            return True
        time.sleep(poll_interval)
    return False


def is_cli_busy(pane_content: str) -> bool:
    """Detect if Claude Code is still processing."""
    tail_lines = pane_content.strip().split("\n")[-10:]
    tail = "\n".join(tail_lines)

    busy_patterns = [
        r"Sprouting",
        r"Doing",
        r"Reading",
        r"Thinking",
        r"Searching",
        r"Planning",
        r"Generating",
        r"Analyzing",
        r"Running",
        r"queued messages",
        r"[✶✽·○●] \w",
    ]

    for pattern in busy_patterns:
        if re.search(pattern, tail, re.IGNORECASE):
            return True

    return False


def is_cli_ready(pane_content: str) -> bool:
    """Detect if Claude Code is at a clean input prompt."""
    lines = pane_content.strip().split("\n")
    if not lines:
        return False

    tail_lines = [l for l in lines[-5:] if l.strip()]
    if not tail_lines:
        return False

    last_line = tail_lines[-1].strip()

    if re.search(r"❯\s*$", last_line):
        return not is_cli_busy(pane_content)

    if re.search(r"[>$❯]\s*$", last_line):
        return not is_cli_busy(pane_content)

    return False


def count_content_lines(pane: str, previous: str) -> int:
    """Count how many new non-empty lines appeared since previous capture."""
    prev_lines = set(previous.strip().split("\n"))
    new_lines = [l for l in pane.strip().split("\n") if l.strip() and l not in prev_lines]
    return len(new_lines)


def wait_for_response(
    session_name: str,
    ready_pattern: str,
    previous_output: str,
    timeout: int = 120,
    poll_interval: float = 2.0,
    idle_threshold: float = 10.0,
    min_response_lines: int = 3,
) -> str:
    """Wait for Claude Code to finish responding and return the new output."""
    start = time.time()
    last_output = previous_output
    last_change = time.time()
    saw_busy = False
    saw_substantial_content = False
    peak_new_lines = 0

    while time.time() - start < timeout:
        current = capture_pane(session_name)

        if current != last_output:
            last_output = current
            last_change = time.time()

            new_lines = count_content_lines(current, previous_output)
            peak_new_lines = max(peak_new_lines, new_lines)

            if new_lines >= min_response_lines:
                saw_substantial_content = True

            if is_cli_busy(current):
                saw_busy = True

        if saw_substantial_content:
            idle_time = time.time() - last_change

            if saw_busy and not is_cli_busy(current) and is_cli_ready(current):
                time.sleep(0.5)
                return capture_pane(session_name)

            if idle_time > idle_threshold:
                return current

        if time.time() - start > timeout * 0.8:
            if current != previous_output:
                return current

        time.sleep(poll_interval)

    return last_output


# =============================================================================
# Pattern Matching
# =============================================================================

def check_assertions(output: str, assertions: list[dict]) -> list[dict]:
    """Check assertions against captured output."""
    results = []
    for assertion in assertions:
        desc = assertion.get("description", assertion.get("pattern", ""))
        pattern = assertion["pattern"]
        assert_type = assertion.get("type", "contains")

        if assert_type == "contains":
            passed = pattern.lower() in output.lower()
            evidence = f"Found '{pattern}'" if passed else f"'{pattern}' not found in output"
        elif assert_type == "regex":
            match = re.search(pattern, output, re.IGNORECASE | re.MULTILINE)
            passed = match is not None
            evidence = f"Matched: {match.group(0)[:80]}" if passed else f"Pattern /{pattern}/ not matched"
        elif assert_type == "not_contains":
            passed = pattern.lower() not in output.lower()
            evidence = "Correctly absent" if passed else f"Unexpectedly found '{pattern}'"
        else:
            passed = False
            evidence = f"Unknown assertion type: {assert_type}"

        results.append({
            "description": desc,
            "passed": passed,
            "evidence": evidence,
            "type": assert_type,
            "pattern": pattern,
        })

    return results


# =============================================================================
# Scenario Runners
# =============================================================================

def run_scenario_cli(
    scenario: dict,
    plugin_root: str,
    timeout_response: int = 120,
    verbose: bool = False,
    debug: bool = False,
) -> dict:
    """Run a scenario using non-interactive CLI mode (claude -p).

    Uses -p for each prompt with --resume to maintain session context.
    """
    results = {
        "scenario": scenario["name"],
        "description": scenario.get("description", ""),
        "cli": "claude",
        "session": None,
        "steps": [],
        "start_time": time.time(),
    }

    session_id = None

    # Validate read-only prompts
    safety_issues = validate_prompts_readonly(scenario["steps"])
    if safety_issues:
        results["error"] = "Unsafe prompts for auto-approve mode"
        results["safety_issues"] = safety_issues
        if verbose:
            for issue in safety_issues:
                console.print(f"  [red]BLOCKED:[/red] {issue}")
        return results

    for step in scenario["steps"]:
        step_name = step.get("name", f"step-{len(results['steps']) + 1}")
        prompt = step["prompt"]
        step_timeout = step.get("timeout", timeout_response)

        if verbose:
            console.print(f"\n[cyan]Step: {step_name}[/cyan]")
            console.print(f"[dim]Prompt: {prompt}[/dim]")

        cmd = [
            "claude", "-p", prompt,
            "--dangerously-skip-permissions",
            "--output-format", "json",
        ]
        if session_id:
            cmd.append(f"--resume={session_id}")

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=step_timeout,
                cwd=plugin_root,
            )
            output = proc.stdout
        except subprocess.TimeoutExpired:
            output = ""
            if verbose:
                console.print(f"  [yellow]Timeout ({step_timeout}s)[/yellow]")

        # Parse JSONL output
        assistant_text = ""
        for line in output.split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
                etype = event.get("type", "")

                if etype == "result":
                    sid = event.get("sessionId")
                    if sid:
                        session_id = sid
                        results["session"] = sid

                if etype == "assistant.message":
                    text = event.get("data", {}).get("content", "")
                    if text:
                        assistant_text += text + "\n"

                if etype in ("assistant.tool_use", "tool.output"):
                    tool_text = json.dumps(event.get("data", {}))
                    assistant_text += tool_text + "\n"

            except json.JSONDecodeError:
                assistant_text += line + "\n"

        assertion_results = []
        if step.get("assertions"):
            assertion_results = check_assertions(assistant_text, step["assertions"])

        passed = all(a["passed"] for a in assertion_results) if assertion_results else True

        step_result = {
            "name": step_name,
            "prompt": prompt,
            "passed": passed,
            "assertions": assertion_results,
            "output_length": len(assistant_text),
        }

        if verbose:
            for a in assertion_results:
                status = "[green]PASS[/green]" if a["passed"] else "[red]FAIL[/red]"
                console.print(f"  {status} {a['description']}: {a['evidence'][:60]}")

        if debug and assistant_text.strip():
            display = assistant_text.strip()[:2000]
            console.print(Panel(
                display + ("\n..." if len(assistant_text) > 2000 else ""),
                title=f"[dim]response: {step_name}[/dim]",
                border_style="dim",
            ))

        results["steps"].append(step_result)

        pause = step.get("pause_after", 1)
        if pause > 0:
            time.sleep(pause)

    results["end_time"] = time.time()
    results["duration_seconds"] = round(results["end_time"] - results["start_time"], 1)

    total = len(results["steps"])
    passed = sum(1 for s in results["steps"] if s["passed"])
    results["summary"] = {"total_steps": total, "passed": passed, "failed": total - passed}

    return results


def run_scenario_tmux(
    scenario: dict,
    plugin_root: str,
    timeout_ready: int = 60,
    timeout_response: int = 120,
    verbose: bool = False,
    debug: bool = False,
    skip_permissions: bool = True,
) -> dict:
    """Run a multi-prompt test scenario via tmux interactive session."""
    session_name = f"{SESSION_PREFIX}-{uuid.uuid4().hex[:8]}"
    ready_pattern = scenario.get("ready_pattern", r"\$|>|❯")
    results = {
        "scenario": scenario["name"],
        "description": scenario.get("description", ""),
        "cli": "claude",
        "session": session_name,
        "steps": [],
        "start_time": time.time(),
    }

    if skip_permissions:
        safety_issues = validate_prompts_readonly(scenario["steps"])
        if safety_issues:
            results["error"] = "Unsafe prompts for skip-permissions mode"
            results["safety_issues"] = safety_issues
            if verbose:
                console.print("[red]Safety check failed — prompts contain action verbs:[/red]")
                for issue in safety_issues:
                    console.print(f"  [red]BLOCKED:[/red] {issue}")
            return results

    try:
        if verbose:
            console.print(f"[blue]Creating session:[/blue] {session_name}")
        create_session(session_name, plugin_root, skip_permissions=skip_permissions)

        if verbose:
            console.print("[blue]Waiting for claude to be ready...[/blue]")
        if not wait_for_ready(session_name, ready_pattern, timeout=timeout_ready):
            results["error"] = f"claude did not become ready within {timeout_ready}s"
            return results

        if verbose:
            console.print("[green]claude is ready[/green]")

        for step in scenario["steps"]:
            step_name = step.get("name", f"step-{len(results['steps']) + 1}")
            prompt = step["prompt"]
            step_timeout = step.get("timeout", timeout_response)

            if verbose:
                console.print(f"\n[cyan]Step: {step_name}[/cyan]")
                console.print(f"[dim]Prompt: {prompt}[/dim]")

            before = capture_pane(session_name)
            send_prompt(session_name, prompt)

            after = wait_for_response(
                session_name,
                ready_pattern,
                before,
                timeout=step_timeout,
            )

            new_output = after[len(before):] if after.startswith(before[:100]) else after

            assertion_results = []
            if step.get("assertions"):
                assertion_results = check_assertions(after, step["assertions"])

            passed = all(a["passed"] for a in assertion_results) if assertion_results else True

            step_result = {
                "name": step_name,
                "prompt": prompt,
                "passed": passed,
                "assertions": assertion_results,
                "output_length": len(new_output),
            }

            if verbose:
                for a in assertion_results:
                    status = "[green]PASS[/green]" if a["passed"] else "[red]FAIL[/red]"
                    console.print(f"  {status} {a['description']}: {a['evidence'][:60]}")

            if debug:
                full_pane = capture_pane(session_name, history=200)
                pane_lines = [l for l in full_pane.split("\n") if l.strip()]
                display_output = "\n".join(pane_lines[-40:])
                if display_output:
                    console.print(Panel(
                        display_output[:3000] + ("\n..." if len(display_output) > 3000 else ""),
                        title=f"[dim]tmux pane: {step_name}[/dim]",
                        border_style="dim",
                    ))

            if debug or step.get("capture_output", False):
                step_result["output"] = new_output

            results["steps"].append(step_result)

            pause = step.get("pause_after", 2)
            if pause > 0:
                time.sleep(pause)

    except Exception as e:
        results["error"] = str(e)
    finally:
        results["end_time"] = time.time()
        results["duration_seconds"] = round(results["end_time"] - results["start_time"], 1)
        kill_session(session_name)

    total = len(results["steps"])
    passed = sum(1 for s in results["steps"] if s["passed"])
    results["summary"] = {"total_steps": total, "passed": passed, "failed": total - passed}

    return results


# =============================================================================
# Display
# =============================================================================

def display_results(results: dict):
    """Display scenario results."""
    summary = results.get("summary", {})

    if "error" in results:
        console.print(Panel(
            f"[red]Error:[/red] {results['error']}",
            title=results["scenario"],
        ))
        return

    table = Table(title=f"Scenario: {results['scenario']}")
    table.add_column("Step", style="cyan")
    table.add_column("Prompt", max_width=50)
    table.add_column("Status", justify="center")
    table.add_column("Assertions", justify="center")

    for step in results["steps"]:
        status = "[green]PASS[/green]" if step["passed"] else "[red]FAIL[/red]"
        assertion_count = len(step.get("assertions", []))
        passed_count = sum(1 for a in step.get("assertions", []) if a["passed"])
        table.add_row(
            step["name"],
            step["prompt"][:50],
            status,
            f"{passed_count}/{assertion_count}" if assertion_count else "-",
        )

    console.print(table)

    for step in results["steps"]:
        failed = [a for a in step.get("assertions", []) if not a["passed"]]
        if failed:
            console.print(f"\n[red]{step['name']} failures:[/red]")
            for a in failed:
                console.print(f"  [red]FAIL:[/red] {a['description']}")
                console.print(f"        {a['evidence']}")

    console.print(
        f"\n[bold]Result:[/bold] {summary['passed']}/{summary['total_steps']} steps passed "
        f"({results.get('duration_seconds', '?')}s)"
    )


# =============================================================================
# Main
# =============================================================================

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Multi-prompt session testing via tmux")
    parser.add_argument("--scenario", required=True, help="Path to scenario JSON file")
    parser.add_argument("--root", default=".", help="Plugin root directory (default: cwd)")
    parser.add_argument("--mode", default="cli", choices=["cli", "tmux"], help="Execution mode (default: cli)")
    parser.add_argument("--timeout-ready", type=int, default=60, help="Seconds to wait for CLI startup")
    parser.add_argument("--timeout-response", type=int, default=120, help="Seconds to wait per response")
    parser.add_argument("--dry-run", action="store_true", help="Show scenario without running")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--debug", action="store_true", help="Show pane captures for each step")
    parser.add_argument("--save-output", help="Save full results JSON to this path")
    args = parser.parse_args()

    plugin_root = str(Path(args.root).resolve())

    if args.debug:
        args.verbose = True

    # Load scenario
    scenario_path = Path(args.scenario)
    if not scenario_path.is_absolute():
        scenario_path = Path(plugin_root) / scenario_path
    if not scenario_path.exists():
        console.print(f"[red]Error:[/red] {scenario_path} not found")
        raise SystemExit(1)

    scenario = json.loads(scenario_path.read_text())

    if args.dry_run:
        console.print(Panel(
            f"[bold]{scenario['name']}[/bold]\n"
            f"{scenario.get('description', '')}\n\n"
            f"Mode: {args.mode}\n"
            f"Steps: {len(scenario['steps'])}",
            title="Scenario (dry run)",
        ))
        for i, step in enumerate(scenario["steps"], 1):
            assertions = len(step.get("assertions", []))
            console.print(f"  {i}. [cyan]{step.get('name', f'step-{i}')}[/cyan]: {step['prompt'][:60]}")
            if assertions:
                console.print(f"     {assertions} assertion(s)")
        raise SystemExit(0)

    if args.mode == "tmux":
        try:
            subprocess.run(["tmux", "-V"], capture_output=True, timeout=5, check=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            console.print("[red]Error:[/red] tmux not found (required for tmux mode)")
            raise SystemExit(1)

        results = run_scenario_tmux(
            scenario=scenario,
            plugin_root=plugin_root,
            timeout_ready=args.timeout_ready,
            timeout_response=args.timeout_response,
            verbose=args.verbose,
            debug=args.debug,
        )
    else:
        results = run_scenario_cli(
            scenario=scenario,
            plugin_root=plugin_root,
            timeout_response=args.timeout_response,
            verbose=args.verbose,
            debug=args.debug,
        )

    if args.json:
        console.print_json(json.dumps(results, indent=2, default=str))
    else:
        display_results(results)

    if args.save_output:
        Path(args.save_output).write_text(json.dumps(results, indent=2, default=str))
        console.print(f"\n[dim]Results saved to {args.save_output}[/dim]")

    all_passed = results.get("summary", {}).get("failed", 1) == 0
    raise SystemExit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
