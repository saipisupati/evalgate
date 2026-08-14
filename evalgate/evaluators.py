import json
import re
from typing import List, Tuple
from evalgate.models import AssertionResult, AssertionConfig

def evaluate_must_contain(output_text: str, required_str: str) -> AssertionResult:
    passed = required_str.lower() in output_text.lower()
    return AssertionResult(
        assertion_type="must_contain",
        passed=passed,
        expected=f"Substring '{required_str}' present in output",
        actual=output_text[:100] + ("..." if len(output_text) > 100 else ""),
        message=f"Output {'contains' if passed else 'is missing'} required string '{required_str}'."
    )

def evaluate_must_not_contain(output_text: str, forbidden_str: str) -> AssertionResult:
    passed = forbidden_str.lower() not in output_text.lower()
    return AssertionResult(
        assertion_type="must_not_contain",
        passed=passed,
        expected=f"Exclude forbidden substring '{forbidden_str}'",
        actual=output_text[:100] + ("..." if len(output_text) > 100 else ""),
        message=f"Output {'excluded' if passed else 'contains forbidden'} string '{forbidden_str}'."
    )

def evaluate_regex_match(output_text: str, pattern: str) -> AssertionResult:
    matched = bool(re.search(pattern, output_text, re.IGNORECASE))
    return AssertionResult(
        assertion_type="regex_match",
        passed=matched,
        expected=f"Match regex pattern: {pattern}",
        actual=output_text[:100] + ("..." if len(output_text) > 100 else ""),
        message=f"Output {'matched' if matched else 'failed to match'} regex pattern '{pattern}'."
    )

def evaluate_json_schema(output_text: str, required_keys: List[str]) -> AssertionResult:
    try:
        data = json.loads(output_text)
        if not isinstance(data, dict):
            return AssertionResult(
                assertion_type="json_schema",
                passed=False,
                expected=f"Valid JSON object containing keys: {required_keys}",
                actual="Valid JSON but not an object (dict)",
                message="Output is valid JSON but not a JSON object."
            )
        missing = [k for k in required_keys if k not in data]
        passed = len(missing) == 0
        return AssertionResult(
            assertion_type="json_schema",
            passed=passed,
            expected=f"JSON object with keys: {required_keys}",
            actual=f"Found keys: {list(data.keys())}",
            message=f"JSON contains all required keys" if passed else f"Missing required keys: {missing}"
        )
    except json.JSONDecodeError:
        return AssertionResult(
            assertion_type="json_schema",
            passed=False,
            expected=f"Valid JSON object with keys: {required_keys}",
            actual=output_text[:100] + ("..." if len(output_text) > 100 else ""),
            message="Output is not valid JSON."
        )

def run_assertion(output_text: str, config: AssertionConfig) -> AssertionResult:
    a_type = config.type
    if a_type == "must_contain":
        return evaluate_must_contain(output_text, config.value or "")
    elif a_type == "must_not_contain":
        return evaluate_must_not_contain(output_text, config.value or "")
    elif a_type == "regex_match":
        return evaluate_regex_match(output_text, config.pattern or "")
    elif a_type == "json_schema":
        return evaluate_json_schema(output_text, config.required_keys or [])
    else:
        return AssertionResult(
            assertion_type=a_type,
            passed=False,
            expected="Supported assertion type",
            actual=a_type,
            message=f"Unsupported assertion type '{a_type}'"
        )
