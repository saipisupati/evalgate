import pytest
from evalgate.generator import SyntheticGenerator

@pytest.mark.asyncio
async def test_synthetic_generator_mock_cases():
    gen = SyntheticGenerator()
    cases = await gen.generate_cases(agent_description="Test Support Bot", count=2, live=False)
    assert len(cases) == 2
    assert "synth_test_1" in cases[0]["id"]
    assert len(cases[0]["assertions"]) > 0
