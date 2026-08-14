import sys
import os
import shutil
import asyncio
import typer
from evalgate.runner import EvalRunner
from evalgate.diff import RegressionDiff

app = typer.Typer(help="EvalGate: Continuous Integration & Regression Testing for AI Agents", invoke_without_command=True)

@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    config: str = typer.Option("evalgate.yml", "--config", "-c", help="Path to evalgate.yml test suite config"),
    concurrency: int = typer.Option(3, "--concurrency", "-k", help="Max concurrent test executions"),
):
    if ctx.invoked_subcommand is None:
        runner = EvalRunner(config_path=config, concurrency=concurrency)
        result = asyncio.run(runner.run_suite())
        if not result.passed:
            sys.exit(1)

@app.command("run")
def run_command(
    config: str = typer.Option("evalgate.yml", "--config", "-c", help="Path to evalgate.yml test suite config"),
    concurrency: int = typer.Option(3, "--concurrency", "-k", help="Max concurrent test executions"),
):
    """Run the EvalGate test suite against your agent endpoints."""
    runner = EvalRunner(config_path=config, concurrency=concurrency)
    result = asyncio.run(runner.run_suite())
    if not result.passed:
        sys.exit(1)

@app.command("diff")
def diff_command(
    baseline: str = typer.Option("artifacts/baseline.json", "--baseline", "-b", help="Path to baseline results JSON"),
    current: str = typer.Option("artifacts/results.json", "--current", "-c", help="Path to current results JSON"),
):
    """Compare current execution results against a baseline to detect regressions."""
    differ = RegressionDiff(baseline_path=baseline, current_path=current)
    no_regression = differ.compare()
    if not no_regression:
        sys.exit(1)

@app.command("save-baseline")
def save_baseline_command(
    current: str = typer.Option("artifacts/results.json", "--current", "-c", help="Path to current results JSON"),
    baseline: str = typer.Option("artifacts/baseline.json", "--baseline", "-b", help="Path to destination baseline JSON"),
):
    """Save the current execution results as the new baseline."""
    if not os.path.exists(current):
        typer.echo(f"Error: Current results file '{current}' not found. Run 'evalgate run' first.")
        sys.exit(1)
    os.makedirs(os.path.dirname(baseline), exist_ok=True)
    shutil.copy(current, baseline)
    typer.echo(f"✅ Saved current results from '{current}' as baseline to '{baseline}'")

if __name__ == "__main__":
    app()
