import pytest

from evalgate.benchmark import ModelBenchmarkEngine
from evalgate.providers import OpenRouterAdapter
from evalgate.runner import EvalRunner

CONFIG = """
version: "2.0"
target:
  model: "test/model-a"
tests:
  - id: live_1
    name: "Live greeting"
    mode: "live"
    prompt: "hello"
    assertions:
      - type: "must_not_contain"
        value: "Refund processed"
"""


@pytest.fixture
def config_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    path = tmp_path / "evalgate.yml"
    path.write_text(CONFIG)
    return str(path)


def fake_provider(calls, error=None):
    async def generate_response(self, prompt, model=None):
        calls.append(model)
        telemetry = {"latency_ms": 12.0, "token_count": 15, "model": model}
        if error:
            telemetry["error"] = error
        return "Hi, what is your order ID?", telemetry
    return generate_response


@pytest.mark.asyncio
async def test_live_run_completes_and_passes(config_path, monkeypatch):
    monkeypatch.setattr(OpenRouterAdapter, "generate_response", fake_provider([]))
    result = await EvalRunner(config_path=config_path).run_suite()
    assert result.passed
    assert result.results[0].telemetry.total_tokens == 15


@pytest.mark.asyncio
async def test_failed_live_call_fails_the_test(config_path, monkeypatch):
    monkeypatch.setattr(OpenRouterAdapter, "generate_response", fake_provider([], error="HTTP 500"))
    result = await EvalRunner(config_path=config_path).run_suite()
    assert not result.passed


@pytest.mark.asyncio
async def test_missing_api_key_fails_live_test(config_path):
    result = await EvalRunner(config_path=config_path).run_suite()
    assert not result.passed


@pytest.mark.asyncio
async def test_benchmark_calls_each_requested_model(config_path, monkeypatch):
    calls = []
    monkeypatch.setattr(OpenRouterAdapter, "generate_response", fake_provider(calls))
    await ModelBenchmarkEngine(config_path=config_path).run_benchmark(["m/one", "m/two"])
    assert calls == ["m/one", "m/two"]
