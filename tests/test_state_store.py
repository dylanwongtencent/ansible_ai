from pathlib import Path

from ansible_ai_fabric.state import SQLiteStateStore


def test_state_store_round_trip(tmp_path: Path):
    store = SQLiteStateStore(tmp_path / "runs.sqlite3")
    store.create_run("run-1", "demo", "workflow.yml", {"inputs": {"x": 1}, "steps": {}})
    store.record_step(
        "run-1",
        step_index=0,
        step_id="first",
        status="succeeded",
        started_at="2026-01-01T00:00:00Z",
        finished_at="2026-01-01T00:00:01Z",
        output={"ok": True},
    )
    store.update_run("run-1", status="succeeded", current_step=1, context={"inputs": {"x": 1}, "steps": {}}, finished=True)
    run = store.get_run("run-1")
    assert run is not None
    assert run["run_id"] == "run-1"
    assert run["steps"][0]["step_id"] == "first"
    assert run["steps"][0]["output"]["ok"] is True
