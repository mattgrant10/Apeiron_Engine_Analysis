from datetime import datetime

from usdems_core.contracts import (
    AnalysisState,
    DistributionClassification,
    ExecutionProgressSummary,
    GatingDecisions,
    NextStep,
    OutputEnvelope,
    PipelineStage,
    PreprocessConfig,
    SimulationParams,
    TailSettings,
    DependencySettings,
    TablePayload,
    ChartSpec,
)
from usdems_core.hashing import build_cache_hash


def test_cache_hash_is_deterministic() -> None:
    args = {
        "dataset_fingerprint": "abc",
        "preprocess_config": {"x": 1},
        "tail_settings": {"t": 2},
        "dependency_settings": {"d": 3},
        "simulation_params": {"s": 4},
        "algorithm_versions": {"tail": "v1"},
    }
    h1 = build_cache_hash(**args)
    h2 = build_cache_hash(**args)
    assert h1 == h2


def test_output_envelope_contract() -> None:
    state = AnalysisState(
        run_id="r1",
        dataset_fingerprint="fp",
        selected_variables=["x"],
        preprocessing_config=PreprocessConfig(),
        tail_settings=TailSettings(),
        dependency_settings=DependencySettings(),
        simulation_params=SimulationParams(),
        gating=GatingDecisions(),
        cache_hash="h",
        current_stage=PipelineStage.COMPLETE,
        created_at=datetime.utcnow(),
    )
    env = OutputEnvelope(
        run_id=state.run_id,
        cache_hash=state.cache_hash,
        kpis={"ok": True},
        tables=[TablePayload(table_id="t", title="T", headers=["a"], rows=[[1]])],
        charts_meta=[ChartSpec(chart_id="c", chart_type="line", payload={})],
        classification_labels=[
            DistributionClassification(
                variable="x",
                dist_family="unknown",
                tail_class="heavy_tail",
                stationarity_class="stationary",
                dependence_class="weak",
                fit_quality="medium",
                confidence_score=0.7,
            )
        ],
        next_step_recommendations=[NextStep(action="next", reason="test")],
        execution_progress=ExecutionProgressSummary(),
    )
    assert env.run_id == "r1"
