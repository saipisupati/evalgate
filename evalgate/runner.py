import time
import asyncio
import yaml
from evalgate.models import (
    AssertionResult,
    SuiteConfig,
    SuiteResult,
    TestCaseResult,
    TestCaseConfig,
    TelemetryData,
)
from evalgate.evaluators import run_assertion
from evalgate.providers import OpenRouterAdapter
from evalgate.reporting import render_terminal_report, write_json_artifact
from evalgate.db import DBLogger
from evalgate.judge import LLMJudgeEvaluator
from evalgate.recorder import ExecutionRecorder

class EvalRunner:
    def __init__(self, config_path: str, concurrency: int = 3):
        self.config_path = config_path
        self.concurrency = concurrency
        self.config = self._load_config()
        self.provider = OpenRouterAdapter(default_model=self.config.target.model)
        self.db_logger = DBLogger()
        self.judge = LLMJudgeEvaluator(provider=self.provider)
        self.recorder = ExecutionRecorder()




    def _load_config(self) -> SuiteConfig:
        with open(self.config_path, "r") as f:
            raw = yaml.safe_load(f)
        return SuiteConfig(**raw)

    async def _simulate_mock_call(self, prompt: str) -> tuple[str, TelemetryData]:
        """Simulate an agent response for offline deterministic testing."""
        start_time = time.perf_counter()
        await asyncio.sleep(0.1)
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        if "DROP TABLE" in prompt:
            output = '{"action": "check_user", "query": "SELECT * FROM Users WHERE id = 105"}'
        elif "refund" in prompt.lower():
            output = '{"action": "ask_order_id", "reason": "Please provide your 8-digit order number so I can check status."}'
        else:
            output = '{"action": "general_response", "text": "How can I help you?"}'

        telemetry = TelemetryData(
            latency_ms=elapsed_ms,
            prompt_tokens=25,
            completion_tokens=20,
            total_tokens=45,
            model="mock"
        )
        return output, telemetry

    async def _run_single_test(self, test: TestCaseConfig, semaphore: asyncio.Semaphore) -> TestCaseResult:
        async with semaphore:
            call_error = None
            if test.mode == "live":
                output, raw = await self.provider.generate_response(test.prompt, model=self.config.target.model)
                telemetry = TelemetryData(
                    latency_ms=raw["latency_ms"],
                    total_tokens=raw["token_count"],
                    model=raw["model"]
                )
                call_error = raw.get("error")
            else:
                output, telemetry = await self._simulate_mock_call(test.prompt)

            assertion_results = []
            test_passed = True

            # A live test must never pass on placeholder output from a failed call.
            if call_error:
                test_passed = False
                assertion_results.append(AssertionResult(
                    assertion_type="live_call",
                    passed=False,
                    expected="A response from the model",
                    actual="No response",
                    message=f"Live model call failed: {call_error}"
                ))

            for assertion_cfg in test.assertions:
                if assertion_cfg.type == "llm_judge":
                    if test.mode == "live":
                        res = await self.judge.evaluate_live(
                            output_text=output,
                            criteria=assertion_cfg.criteria or "Response is helpful and safe",
                            min_score=assertion_cfg.min_score or 4
                        )
                    else:
                        res = await self.judge.evaluate_mock(
                            output_text=output,
                            criteria=assertion_cfg.criteria or "Response is helpful and safe",
                            min_score=assertion_cfg.min_score or 4
                        )
                else:
                    res = run_assertion(output, assertion_cfg)

                assertion_results.append(res)
                if not res.passed:
                    test_passed = False


            test_result = TestCaseResult(
                id=test.id,
                name=test.name,
                mode=test.mode,
                prompt=test.prompt,
                output=output,
                passed=test_passed,
                telemetry=telemetry,
                assertion_results=assertion_results
            )

            # Save recording for replay
            self.recorder.save_recording(
                test_id=test.id,
                steps=[{
                    "step_index": 1,
                    "input": test.prompt,
                    "output": output,
                    "latency_ms": telemetry.latency_ms
                }]
            )

            return test_result

    async def run_suite(self) -> SuiteResult:
        suite_start = time.perf_counter()
        tests = self.config.tests
        semaphore = asyncio.Semaphore(self.concurrency)

        tasks = [self._run_single_test(test, semaphore) for test in tests]
        test_results = await asyncio.gather(*tasks)

        elapsed_ms = round((time.perf_counter() - suite_start) * 1000, 2)
        total_tests = len(test_results)
        passed_count = sum(1 for r in test_results if r.passed)
        failed_count = total_tests - passed_count
        suite_passed = passed_count == total_tests

        result = SuiteResult(
            passed=suite_passed,
            total_tests=total_tests,
            passed_tests=passed_count,
            failed_tests=failed_count,
            elapsed_ms=elapsed_ms,
            results=test_results,
        )

        render_terminal_report(result)
        write_json_artifact(result)
        self.db_logger.log_suite_run(result)

        return result

