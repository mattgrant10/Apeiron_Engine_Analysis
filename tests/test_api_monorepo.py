import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_dataset_ingest_and_analysis_api() -> None:
    payload = {"records": [{"x": float(i), "y": float(i * 2)} for i in range(150)], "dataset_id": "d1"}
    r = client.post("/datasets/ingest/api", json=payload)
    assert r.status_code == 200
    dataset_id = r.json()["dataset_id"]

    run = client.post("/analysis/run", json={"dataset_id": dataset_id, "selected_variables": ["x", "y"]})
    assert run.status_code == 200
    run_id = run.json()["run_id"]

    out = client.get(f"/analysis/{run_id}/results")
    assert out.status_code == 200
    assert "tables" in out.json()
