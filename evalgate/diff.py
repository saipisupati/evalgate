import json
import os
from typing import Dict, Any
from rich.console import Console
from rich.table import Table

console = Console()

class RegressionDiff:
    """Engine for comparing current execution artifacts against a baseline run."""
    def __init__(self, baseline_path: str = "artifacts/baseline.json", current_path: str = "artifacts/results.json"):
        self.baseline_path = baseline_path
        self.current_path = current_path

    def _load_json(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Result artifact file not found at: {path}")
        with open(path, "r") as f:
            return json.load(f)

    def compare(self) -> bool:
        if not os.path.exists(self.baseline_path):
            console.print(f"⚠️ [yellow]No baseline file found at '{self.baseline_path}'. Setting current run as baseline.[/yellow]")
            return True

        baseline = self._load_json(self.baseline_path)
        current = self._load_json(self.current_path)

        console.print(f"\n🔍 [bold cyan]EvalGate Regression Diff Analysis[/bold cyan]")
        console.print(f"Baseline: [dim]{self.baseline_path}[/dim] ──► Current: [dim]{self.current_path}[/dim]\n")

        # Calculate high-level deltas
        passed_delta = current["passed_tests"] - baseline["passed_tests"]
        failed_delta = current["failed_tests"] - baseline["failed_tests"]
        time_delta = round(current["elapsed_ms"] - baseline["elapsed_ms"], 2)

        table = Table(title="Suite Metrics Comparison", show_lines=True)
        table.add_column("Metric", style="bold white")
        table.add_column("Baseline", style="dim")
        table.add_column("Current", style="bold")
        table.add_column("Delta / Change", justify="center")

        time_color = "red" if time_delta > 50 else "green"
        time_sign = "+" if time_delta > 0 else ""
        table.add_row(
            "Elapsed Time (ms)",
            f"{baseline['elapsed_ms']}ms",
            f"{current['elapsed_ms']}ms",
            f"[{time_color}]{time_sign}{time_delta}ms[/{time_color}]"
        )

        pass_color = "green" if passed_delta >= 0 else "red"
        pass_sign = "+" if passed_delta > 0 else ""
        table.add_row(
            "Passed Tests",
            str(baseline["passed_tests"]),
            str(current["passed_tests"]),
            f"[{pass_color}]{pass_sign}{passed_delta}[/{pass_color}]"
        )

        table.add_row(
            "Failed Tests",
            str(baseline["failed_tests"]),
            str(current["failed_tests"]),
            f"[red]+{failed_delta}[/red]" if failed_delta > 0 else "[green]0[/green]"
        )

        console.print(table)

        has_regression = failed_delta > 0
        if has_regression:
            console.print(f"\n🚨 [bold red]REGRESSION DETECTED: {failed_delta} previously passing test(s) failed![/bold red]\n")
        else:
            console.print("\n🎉 [bold green]NO REGRESSION: All baseline guardrails maintained![/bold green]\n")

        return not has_regression
