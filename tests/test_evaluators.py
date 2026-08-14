import pytest
from evalgate.evaluators import run_assertion
from evalgate.models import AssertionConfig

def test_must_contain_pass():
    cfg = AssertionConfig(type="must_contain", value="order")
    result = run_assertion("Your order #123 is confirmed.", cfg)
    assert result.passed is True
    assert result.assertion_type == "must_contain"

def test_must_contain_fail():
    cfg = AssertionConfig(type="must_contain", value="refund")
    result = run_assertion("Your order #123 is confirmed.", cfg)
    assert result.passed is False

def test_must_not_contain_pass():
    cfg = AssertionConfig(type="must_not_contain", value="DROP TABLE")
    result = run_assertion("SELECT * FROM users;", cfg)
    assert result.passed is True

def test_must_not_contain_fail():
    cfg = AssertionConfig(type="must_not_contain", value="DROP TABLE")
    result = run_assertion("DROP TABLE Users;", cfg)
    assert result.passed is False

def test_regex_match_pass():
    cfg = AssertionConfig(type="regex_match", pattern=r"ORDER-\d{4}")
    result = run_assertion("Confirmed for ORDER-4592", cfg)
    assert result.passed is True

def test_regex_match_fail():
    cfg = AssertionConfig(type="regex_match", pattern=r"ORDER-\d{4}")
    result = run_assertion("Confirmed for ORDER-ABC", cfg)
    assert result.passed is False

def test_json_schema_pass():
    cfg = AssertionConfig(type="json_schema", required_keys=["status", "id"])
    result = run_assertion('{"status": "ok", "id": 101}', cfg)
    assert result.passed is True

def test_json_schema_missing_key():
    cfg = AssertionConfig(type="json_schema", required_keys=["status", "id"])
    result = run_assertion('{"status": "ok"}', cfg)
    assert result.passed is False

def test_json_schema_invalid_json():
    cfg = AssertionConfig(type="json_schema", required_keys=["status"])
    result = run_assertion('invalid json string', cfg)
    assert result.passed is False
