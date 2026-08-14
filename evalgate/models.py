from typing import List, Optional, Any
from pydantic import BaseModel

class AssertionConfig(BaseModel):
    type: str
    value: Optional[str] = None
    pattern: Optional[str] = None
    required_keys: Optional[List[str]] = None
    criteria: Optional[str] = None
    min_score: Optional[int] = 4


class TestCaseConfig(BaseModel):
    id: str
    name: str
    prompt: str
    mode: str = "mock"  # "mock" or "live"
    expected_tool_call: Optional[str] = None
    assertions: List[AssertionConfig]

class TargetConfig(BaseModel):
    model: str = "openrouter/auto"  # Default OpenRouter model
    temperature: float = 0.2

class SuiteConfig(BaseModel):
    version: str = "1.0"
    target: TargetConfig = TargetConfig()
    tests: List[TestCaseConfig]

class AssertionResult(BaseModel):
    assertion_type: str
    passed: bool
    expected: str
    actual: str
    message: str

class TelemetryData(BaseModel):
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    model: str = "mock"

class TestCaseResult(BaseModel):
    id: str
    name: str
    mode: str = "mock"
    passed: bool
    output: str
    telemetry: Optional[TelemetryData] = None
    assertion_results: List[AssertionResult]

class SuiteResult(BaseModel):
    passed: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    elapsed_ms: float = 0.0
    results: List[TestCaseResult]
