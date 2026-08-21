import pytest
from evalgate.recorder import ExecutionRecorder
from evalgate.replay import ReplayEngine

def test_execution_recorder(tmp_path):
    recorder = ExecutionRecorder(record_dir=str(tmp_path))
    filepath = recorder.save_recording(
        test_id="test_demo",
        steps=[{"step_index": 1, "input": "prompt", "output": "output"}]
    )
    assert filepath.endswith("test_demo.json")

    data = recorder.load_recording("test_demo")
    assert data["test_id"] == "test_demo"
    assert len(data["steps"]) == 1

@pytest.mark.asyncio
async def test_replay_engine_cached(tmp_path):
    recorder = ExecutionRecorder(record_dir=str(tmp_path))
    recorder.save_recording(
        test_id="test_demo",
        steps=[
            {"step_index": 1, "input": "prompt 1", "output": "output 1"},
            {"step_index": 2, "input": "prompt 2", "output": "output 2"}
        ]
    )

    engine = ReplayEngine(record_dir=str(tmp_path))
    res = await engine.replay_test(test_id="test_demo", from_step=2)
    assert res["test_id"] == "test_demo"
    assert len(res["replayed_steps"]) == 2
    assert res["replayed_steps"][0]["mode"] == "cached"
