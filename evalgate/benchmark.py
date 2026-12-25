import asyncio
import time
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from evalgate.runner import EvalRunner

console = Console()

class ModelBenchmarkEngine:
    """Engine for running side-by-side multi-model benchmark leaderboards."""
    def __init__(self, config_path: str = "evalgate.yml", concurrency: int = 3):
        self.config_path = config_path
        self.concurrency = concurrency

    async def run_benchmark(self, models: List[str]) -> List[Dict[str, Any]]:
        console.print(f"\n🚀 [bold cyan]EvalGate Multi-Model Benchmark Leaderboard[/bold cyan]")
        console.print(f"Benchmarking suite across {len(models)} target models...\n")

        leaderboard_data = []

        for model in models:
            console.print(f"⚡ Testing Model: [bold yellow]{model}[/bold yellow]...")
            runner = EvalRunner(config_path=self.config_path, concurrency=self.concurrency)
            runner.config.target.model = model
            runner.provider.default_model = model
            
            start = time.perf_counter()
            result = await runner.run_suite()
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            total_tokens = sum(r.telemetry.total_tokens for r in result.results if r.telemetry)
            pass_rate = round((result.passed_tests / result.total_tests * 100), 1) if result.total_tests > 0 else 0.0

            leaderboard_data.append({
                "model": model,
                "passed_tests": result.passed_tests,
                "total_tests": result.total_tests,
                "pass_rate": pass_rate,
                "avg_latency_ms": round(elapsed_ms / max(result.total_tests, 1), 2),
                "total_tokens": total_tokens,
                "passed": result.passed
            })

        # Sort leaderboard by Pass Rate desc, then Avg Latency asc
        leaderboard_data.sort(key=lambda x: (-x["pass_rate"], x["avg_latency_ms"]))

        table = Table(title="🏆 Multi-Model Benchmark Leaderboard", show_lines=True)
        table.add_column("Rank", justify="center", style="bold")
        table.add_column("Model Endpoint", style="bold cyan")
        table.add_column("Pass Rate", justify="center")
        table.add_column("Avg Latency", justify="center", style="yellow")
        table.add_column("Total Tokens", justify="center", style="dim")
        table.add_column("Status", justify="center")

        ranks = ["🥇 1st", "🥈 2nd", "🥉 3rd"] + [f"{i}th" for i in range(4, len(models) + 1)]

        for idx, item in enumerate(leaderboard_data):
            rank_str = ranks[idx] if idx < len(ranks) else f"{idx+1}th"
            pass_color = "green" if item["pass_rate"] == 100.0 else "yellow"
            status_str = "[green]PASSED[/green]" if item["passed"] else "[red]FAILED[/red]"

            table.add_row(
                rank_str,
                item["model"],
                f"[{pass_color}]{item['pass_rate']}% ({item['passed_tests']}/{item['total_tests']})[/{pass_color}]",
                f"{item['avg_latency_ms']}ms",
                str(item["total_tokens"]),
                status_str
            )

        console.print(table)
        console.print("")
        return leaderboard_data
