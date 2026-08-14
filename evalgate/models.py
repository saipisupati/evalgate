from typing import List, Optional, Any
from pydantic import BaseModel

class AssertionConfig(BaseModel):
    type: str
    value: Optional[str] = None
    pattern: Optional[str] = None
    required_keys: Optional[List[str]] = None

class TestCaseConfig(BaseModel):
    id: str
    name: str
    prompt: str
    expected_tool_call: Optional[str] = None
    assertions: List[AssertionConfig]

class TargetConfig(BaseModel):
    model: str = "mock-agent"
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

class TestCaseResult(BaseModel):
    id: str
    name: str
    passed: bool
    output: str
    assertion_results: List[AssertionResult]

class SuiteResult(BaseModel):
    passed: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    results: List[TestCaseResult]
