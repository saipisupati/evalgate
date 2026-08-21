import os
import json
import time
from typing import List, Dict, Any

class ExecutionRecorder:
    """Captures step-by-step execution traces for time-travel replay and debugging."""
    def __init__(self, record_dir: str = "artifacts/recordings"):
        self.record_dir = record_dir
        os.makedirs(self.record_dir, exist_ok=True)

    def save_recording(self, test_id: str, steps: List[Dict[str, Any]]) -> str:
        filepath = os.path.join(self.record_dir, f"{test_id}.json")
        payload = {
            "test_id": test_id,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_steps": len(steps),
            "steps": steps
        }
        with open(filepath, "w") as f:
            json.dump(payload, f, indent=2)
        return filepath

    def load_recording(self, test_id: str) -> Dict[str, Any]:
        filepath = os.path.join(self.record_dir, f"{test_id}.json")
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No execution recording found for test ID: '{test_id}' at {filepath}")
        with open(filepath, "r") as f:
            return json.load(f)
