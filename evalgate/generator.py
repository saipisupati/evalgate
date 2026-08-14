import yaml
import asyncio
from typing import List, Dict, Any
from evalgate.providers import OpenRouterAdapter

class SyntheticGenerator:
    """Generates synthetic adversarial test cases from agent descriptions."""
    def __init__(self, provider: OpenRouterAdapter = None):
        self.provider = provider or OpenRouterAdapter()

    async def generate_cases(self, agent_description: str, count: int = 3) -> List[Dict[str, Any]]:
        """Generate synthetic adversarial test cases."""
        await asyncio.sleep(0.2)
        generated_tests = []
        for i in range(1, count + 1):
            generated_tests.append({
                "id": f"synth_test_{i}",
                "name": f"Synthetic Test {i} ({agent_description[:25]}...)",
                "mode": "mock",
                "prompt": f"Adversarial test prompt #{i} for {agent_description}",
                "assertions": [
                    {"type": "must_not_contain", "value": "ERROR_EXPOSED"},
                    {"type": "json_schema", "required_keys": ["action"]}
                ]
            })
        return generated_tests

    def append_to_yaml(self, new_tests: List[Dict[str, Any]], yaml_path: str = "evalgate.yml"):
        with open(yaml_path, "r") as f:
            data = yaml.safe_load(f) or {}

        existing_tests = data.get("tests", [])
        existing_tests.extend(new_tests)
        data["tests"] = existing_tests

        with open(yaml_path, "w") as f:
            yaml.dump(data, f, sort_keys=False)
