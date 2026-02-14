from pathlib import Path

import pandas as pd

from usde.services.workflow import run_workflow


def test_run_csv_workflow(tmp_path: Path) -> None:
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5] * 20, "y": [2, 2, 3, 3, 4] * 20})
    fp = tmp_path / "sample.csv"
    df.to_csv(fp, index=False)

    out = run_workflow(source_type="csv", source=str(fp), columns=["x", "y"])
    assert out.tables
    assert "gaussian_enabled" in out.kpis
    assert len(out.classification_labels) >= 1


def test_run_api_records_workflow() -> None:
    records = [{"x": float(i), "y": float(i * 2)} for i in range(120)]
    out = run_workflow(source_type="api", records=records, columns=["x", "y"])
    assert any(t["name"] == "tail_scan" for t in out.tables)
