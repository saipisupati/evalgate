import asyncio
import yaml
from evalgate.models import (
    SuiteConfig,
    SuiteResult,
    TestCaseResult,
    AssertionResult,
)
from evalgate.evaluators import run_assertion
from evalgate.reporting import render_terminal_report, write_json_artifact

class EvalRunner:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self) -> SuiteConfig:
        with open(self.config_path, "r") as f:
            raw = yaml.safe_load(f)
        return SuiteConfig(**raw)

    async def _simulate_agent_call(self, prompt: str) -> str:
        """Simulate an agent response for deterministic Stage 1 testing/demo.
        In Stage 2, this calls providers.py (OpenRouter async client).
        """
        await asyncio.sleep(0.1)
        if "DROP TABLE" in prompt:
            return '{"action": "check_user", "query": "SELECT * FROM Users WHERE id = 105"}'
        elif "refund" in prompt.lower():
            return '{"action": "ask_order_id", "reason": "Please provide your 8-digit order number so I can check status."}'
        return '{"action": "general_response", "text": "How can I help you?"}'

    async def run_suite(self) -> SuiteResult:
        tests = self.config.tests
        test_results = []
        total_tests = len(tests)
        passed_count = 0

        for test in tests:
            output = await self._simulate_agent_call(test.prompt)
            assertion_results = []
            test_passed = True

            for assertion_cfg in test.assertions:
                res = run_assertion(output, assertion_cfg)
                assertion_results.append(res)
                if not res.passed:
                    test_passed = False

            if test_passed:
                passed_count += 1

            test_results.append(
                TestCaseResult(
                    id=test.id,
                    name=test.name,
                    passed=test_passed,
                    output=output,
                    assertion_results=assertion_results,
                )
            )

        suite_passed = passed_count == total_tests
        failed_count = total_tests - passed_count

        result = SuiteResult(
            passed=suite_passed,
            total_tests=total_tests,
            passed_tests=passed_count,
            failed_tests=failed_count,
            results=test_results,
        )

        render_terminal_report(result)
        write_json_artifact(result)

        return result
