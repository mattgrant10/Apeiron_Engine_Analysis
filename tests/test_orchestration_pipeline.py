import pandas as pd

from usdems_orchestration import PipelineOrchestrator


def test_orchestrator_e2e_api_ingest_and_analysis() -> None:
    orch = PipelineOrchestrator()
    records = [{"x": float(i), "y": float(i * 3)} for i in range(200)]
    dataset_id = orch.ingest_api(records, dataset_id="d-api")

    run_id, cache_hash = orch.run_analysis(dataset_id=dataset_id, selected_variables=["x", "y"])
    env = orch.get_results(run_id)

    assert cache_hash == env.cache_hash
    assert len(env.tables) >= 2
    assert "gaussian_enabled" in env.kpis


def test_orchestrator_csv_ingest(tmp_path) -> None:
    orch = PipelineOrchestrator()
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5] * 50, "y": [2, 3, 5, 7, 11] * 50})
    fp = tmp_path / "d.csv"
    df.to_csv(fp, index=False)
    dataset_id = orch.ingest_csv(str(fp))
    assert dataset_id
    profile = orch.get_dataset_profile(dataset_id)
    assert profile["rows"] == 250
