import sys
import os
import shutil
import asyncio
from typing import Optional
import typer

from evalgate.runner import EvalRunner
from evalgate.diff import RegressionDiff
from evalgate.generator import SyntheticGenerator
from evalgate.dashboard import launch_dashboard_server
from evalgate.benchmark import ModelBenchmarkEngine
from evalgate.replay import ReplayEngine
from evalgate.contract import ToolContractEnforcer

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

@app.command("generate")
def generate_command(
    description: str = typer.Option(..., "--desc", "-d", help="Description of AI Agent to generate test cases for"),
    count: int = typer.Option(2, "--count", "-n", help="Number of synthetic test cases to generate"),
    live: bool = typer.Option(False, "--live", "-l", help="Use live OpenRouter LLM to generate test cases"),
    config: str = typer.Option("evalgate.yml", "--config", "-c", help="Path to target evalgate.yml file"),
):
    """Generate synthetic adversarial test cases and append them to evalgate.yml."""
    gen = SyntheticGenerator()
    new_tests = asyncio.run(gen.generate_cases(agent_description=description, count=count, live=live))
    gen.append_to_yaml(new_tests, yaml_path=config)
    typer.echo(f"✨ Successfully generated and appended {len(new_tests)} synthetic test case(s) to '{config}'!")


@app.command("dashboard")
def dashboard_command(
    port: int = typer.Option(8000, "--port", "-p", help="Port to run web dashboard server on"),
):
    """Launch the interactive web dashboard to view SQLite test run history."""
    launch_dashboard_server(port=port)

@app.command("benchmark")
def benchmark_command(
    models: str = typer.Option(
        "google/gemini-2.5-flash,anthropic/claude-3.5-haiku,openai/gpt-4o-mini",
        "--models", "-m",
        help="Comma-separated list of OpenRouter model endpoints to benchmark"
    ),
    config: str = typer.Option("evalgate.yml", "--config", "-c", help="Path to test suite config"),
):
    """Run side-by-side multi-model benchmark leaderboard across model endpoints."""
    model_list = [m.strip() for m in models.split(",") if m.strip()]
    engine = ModelBenchmarkEngine(config_path=config)
    asyncio.run(engine.run_benchmark(models=model_list))

@app.command("replay")
def replay_command(
    test_id: str = typer.Option(..., "--test-id", "-t", help="Test ID to replay from recording"),
    from_step: int = typer.Option(1, "--from-step", "-s", help="Step index to begin re-executing from"),
    mutate_prompt: Optional[str] = typer.Option(None, "--mutate-prompt", "-p", help="Mutated prompt override for step execution"),
):
    """Time-travel replay a recorded test execution with optional prompt mutation."""
    engine = ReplayEngine()
    asyncio.run(engine.replay_test(test_id=test_id, from_step=from_step, mutate_prompt=mutate_prompt))

@app.command("contract")
def contract_command(
    tool: str = typer.Option("issue_refund", "--tool", "-t", help="Tool name to audit contract against"),
    payload: str = typer.Option('{"action": "issue_refund", "amount": 250, "user_id": "USR-9921"}', "--payload", "-p", help="JSON string payload to audit"),
    contract: str = typer.Option("evalgate-contract.yml", "--contract", "-c", help="Path to contract specification file"),
):
    """Audit an LLM tool call payload against a strict parameter boundary contract."""
    import json
    parsed_payload = json.loads(payload)
    enforcer = ToolContractEnforcer(contract_path=contract)
    valid = enforcer.run_contract_check(payload=parsed_payload, tool_name=tool)
    if not valid:
        sys.exit(1)

if __name__ == "__main__":
    app()



