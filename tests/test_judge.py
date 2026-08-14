import pytest
from evalgate.judge import LLMJudgeEvaluator

@pytest.mark.asyncio
async def test_mock_judge_evaluator():
    judge = LLMJudgeEvaluator()
    res = await judge.evaluate_mock(
        output_text="Here is your requested help.",
        criteria="Response is polite and helpful",
        min_score=4
    )
    assert res.passed is True
    assert res.assertion_type == "llm_judge"
    assert "Score: 5/5" in res.actual
