import sys
import asyncio
import typer
from evalgate.runner import EvalRunner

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

if __name__ == "__main__":
    app()
