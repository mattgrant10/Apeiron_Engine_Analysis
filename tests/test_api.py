import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient

from usde.api.app import app


client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analysis_run_with_api_records() -> None:
    payload = {
        "source_type": "api",
        "records": [{"x": float(i), "y": float(i * 3)} for i in range(120)],
        "columns": ["x", "y"],
    }
    r = client.post("/analysis/run", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert "tables" in body
    assert "classification_labels" in body
