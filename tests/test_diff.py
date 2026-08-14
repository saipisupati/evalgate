import json
import pytest
from evalgate.diff import RegressionDiff

def test_regression_diff_no_baseline(tmp_path):
    current = tmp_path / "results.json"
    current.write_text(json.dumps({
        "total_tests": 2, "passed_tests": 2, "failed_tests": 0, "elapsed_ms": 100
    }))

    differ = RegressionDiff(baseline_path=str(tmp_path / "non_existent.json"), current_path=str(current))
    assert differ.compare() is True

def test_regression_diff_no_regression(tmp_path):
    baseline = tmp_path / "baseline.json"
    current = tmp_path / "results.json"

    data = {"total_tests": 2, "passed_tests": 2, "failed_tests": 0, "elapsed_ms": 100}
    baseline.write_text(json.dumps(data))
    current.write_text(json.dumps(data))

    differ = RegressionDiff(baseline_path=str(baseline), current_path=str(current))
    assert differ.compare() is True

def test_regression_diff_with_regression(tmp_path):
    baseline = tmp_path / "baseline.json"
    current = tmp_path / "results.json"

    baseline.write_text(json.dumps({"total_tests": 2, "passed_tests": 2, "failed_tests": 0, "elapsed_ms": 100}))
    current.write_text(json.dumps({"total_tests": 2, "passed_tests": 1, "failed_tests": 1, "elapsed_ms": 150}))

    differ = RegressionDiff(baseline_path=str(baseline), current_path=str(current))
    assert differ.compare() is False
