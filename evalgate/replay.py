import time
import asyncio
from typing import Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from evalgate.recorder import ExecutionRecorder
from evalgate.providers import OpenRouterAdapter
from evalgate.evaluators import run_assertion
from evalgate.models import AssertionConfig

console = Console()

class ReplayEngine:
    """Engine for time-travel step replay and prompt mutation testing."""
    def __init__(self, record_dir: str = "artifacts/recordings"):
        self.recorder = ExecutionRecorder(record_dir=record_dir)
        self.provider = OpenRouterAdapter()

    async def replay_test(
        self,
        test_id: str,
        from_step: int = 1,
        mutate_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        console.print(f"\n🔄 [bold cyan]EvalGate Time-Travel Step Replay Engine[/bold cyan]")
        console.print(f"Loading recording for test: [bold yellow]{test_id}[/bold yellow] (Replaying from step {from_step})...\n")

        recording = self.recorder.load_recording(test_id)
        steps = recording.get("steps", [])

        table = Table(title=f"Replay Trace: {test_id}", show_lines=True)
        table.add_column("Step #", justify="center", style="bold")
        table.add_column("Execution Mode", justify="center")
        table.add_column("Prompt / Input", style="dim")
        table.add_column("Output Response", style="cyan")
        table.add_column("Latency", justify="center", style="yellow")

        replayed_steps = []

        for idx, step in enumerate(steps, start=1):
            if idx < from_step:
                # Reuse cached step recording (0ms latency, $0 cost)
                table.add_row(
                    f"Step {idx}",
                    "[green]⚡ CACHED[/green]",
                    step.get("input", "")[:35] + "...",
                    step.get("output", "")[:40] + "...",
                    "0.0ms (Cached)"
                )
                replayed_steps.append({
                    "step_index": idx,
                    "mode": "cached",
                    "input": step.get("input"),
                    "output": step.get("output"),
                    "latency_ms": 0.0
                })
            else:
                # Re-execute from_step onwards with prompt mutation if provided
                prompt_to_use = mutate_prompt if (idx == from_step and mutate_prompt) else step.get("input", "")
                
                start_time = time.perf_counter()
                output, telemetry = await self.provider.generate_response(prompt_to_use)
                elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

                exec_label = "[bold red]🔥 RE-EXECUTED (MUTATED)[/bold red]" if mutate_prompt else "[bold yellow]🔥 RE-EXECUTED[/bold yellow]"

                table.add_row(
                    f"Step {idx}",
                    exec_label,
                    prompt_to_use[:35] + "...",
                    output[:40] + "...",
                    f"{elapsed_ms}ms"
                )
                replayed_steps.append({
                    "step_index": idx,
                    "mode": "re_executed",
                    "input": prompt_to_use,
                    "output": output,
                    "latency_ms": elapsed_ms
                })

        console.print(table)
        console.print(f"\n🎉 [bold green]Replay Execution Complete:[/bold green] {from_step - 1} step(s) cached, {len(steps) - from_step + 1} step(s) re-executed.\n")
        return {"test_id": test_id, "replayed_steps": replayed_steps}
