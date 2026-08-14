import os
import pytest
from evalgate.db import DBLogger
from evalgate.models import SuiteResult, TestCaseResult, AssertionResult

def test_db_logger_flow(tmp_path):
    db_file = tmp_path / "test_evalgate.db"
    logger = DBLogger(db_path=str(db_file))

    suite_result = SuiteResult(
        total_tests=2,
        passed_tests=2,
        failed_tests=0,
        elapsed_ms=150.5,
        passed=True,
        results=[

            TestCaseResult(
                id="test_1",
                name="Test 1",
                mode="mock",
                prompt="Prompt 1",
                output="Output 1",
                passed=True,
                latency_ms=75.0,
                token_count=20,
                assertion_results=[
                    AssertionResult(
                        assertion_type="must_contain",
                        passed=True,
                        expected="Output",
                        actual="Output 1",
                        message="Pass"
                    )
                ]
            )
        ]
    )

    logger.log_suite_run(suite_result)
    recent_runs = logger.fetch_recent_runs(limit=5)
    assert len(recent_runs) >= 1
    latest = recent_runs[0]
    assert latest[2] == 2  # total_tests
    assert latest[3] == 2  # passed_tests

