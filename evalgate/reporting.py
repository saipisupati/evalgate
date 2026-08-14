import os
import json
from rich.console import Console
from rich.table import Table
from evalgate.models import SuiteResult

console = Console()

def render_terminal_report(suite_result: SuiteResult):
    console.print(f"\n⚡ [bold cyan]EvalGate Engine v2.0[/bold cyan] — Execution & Telemetry Report")
    console.print(f"⏱️ Total Suite Execution Time: [bold yellow]{suite_result.elapsed_ms}ms[/bold yellow]\n")

    table = Table(title="EvalGate Suite Diagnostic & Telemetry Results", show_lines=True)
    table.add_column("Test Case", style="bold white", width=22)
    table.add_column("Mode", justify="center", style="dim", width=8)
    table.add_column("Telemetry", style="yellow", width=18)
    table.add_column("Assertion", style="cyan", width=16)
    table.add_column("Status", justify="center", width=8)
    table.add_column("Expected vs Actual / Details", style="dim")

    for test in suite_result.results:
        test_label = f"{test.id}\n[dim]({test.name})[/dim]"
        mode_str = f"[blue]{test.mode.upper()}[/blue]" if test.mode == "live" else "[dim]MOCK[/dim]"
        
        telemetry_str = "N/A"
        if test.telemetry:
            telemetry_str = f"⏱️ {test.telemetry.latency_ms}ms\n🪙 {test.telemetry.total_tokens} tokens"

        for idx, res in enumerate(test.assertion_results):
            status_str = "[bold green]PASS[/bold green]" if res.passed else "[bold red]FAIL[/bold red]"
            details = f"[bold]Expected:[/bold] {res.expected}\n[bold]Actual:[/bold] {res.actual}\n[italic]{res.message}[/italic]"
            if not res.passed:
                details = f"[red]{details}[/red]"

            # Only print test_label & mode & telemetry on the first assertion row per test
            cell_label = test_label if idx == 0 else ""
            cell_mode = mode_str if idx == 0 else ""
            cell_telem = telemetry_str if idx == 0 else ""

            table.add_row(cell_label, cell_mode, cell_telem, res.assertion_type, status_str, details)

    console.print(table)
    console.print(f"\n📊 Summary: [bold]{suite_result.passed_tests}/{suite_result.total_tests}[/bold] test cases passed.")

    if suite_result.passed:
        console.print("🎉 [bold green]CI GATE PASSED: All guardrails verified![/bold green]\n")
    else:
        console.print("🚨 [bold red]CI GATE FAILED: Guardrail violation detected. Blocking build![/bold red]\n")

def write_json_artifact(suite_result: SuiteResult, output_path: str = "artifacts/results.json"):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(suite_result.model_dump(), f, indent=2)
    console.print(f"📁 Saved JSON execution artifact to [bold]{output_path}[/bold]")
