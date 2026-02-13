from pathlib import Path

import pandas as pd

from usde.services.workflow import run_csv_workflow


def test_run_csv_workflow(tmp_path: Path) -> None:
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5] * 20, "y": [2, 2, 3, 3, 4] * 20})
    fp = tmp_path / "sample.csv"
    df.to_csv(fp, index=False)

    out = run_csv_workflow(str(fp), columns=["x", "y"])
    assert out.tables
    assert "gaussian_enabled" in out.kpis
    assert len(out.classification_labels) >= 1
