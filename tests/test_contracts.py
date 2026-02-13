from usde.models.contracts import DistributionClassification, NormalizedDataset, OutputEnvelope


def test_contract_models_construct() -> None:
    nd = NormalizedDataset(
        dataset_id="d1",
        source_type="csv",
        schema_map={"a": "a"},
        feature_types={"a": "continuous"},
        missingness_profile={"a": 0.0},
    )
    cls = DistributionClassification(
        dist_family="student_t",
        tail_class="heavy_tail",
        alpha_estimate=3.2,
        stationarity_class="stationary",
        dependence_class="weak",
        fit_quality="high",
        confidence_score=0.9,
    )
    out = OutputEnvelope(
        tables=[],
        charts_meta=[],
        kpis={},
        classification_labels=[cls],
        next_step_recommendations=[],
        execution_progress={},
    )
    assert nd.dataset_id == "d1"
    assert out.classification_labels[0].dist_family == "student_t"
