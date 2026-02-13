from __future__ import annotations

from typing import Any

import numpy as np
from tabulate import tabulate

from usde.core.state import AnalysisState
from usde.models.contracts import DistributionClassification, OutputEnvelope
from usde.services.dependency_mapper import map_dependencies
from usde.services.normalizer import normalize_csv
from usde.services.simulator import simulate_gbm
from usde.services.tail_scanner import scan_tail
from usde.utils.cache import LRUCache, build_cache_hash

CACHE = LRUCache(max_size=64)


def _classify(alpha: float | None, stationarity_class: str) -> DistributionClassification:
    infinite = alpha is not None and alpha < 2.0
    return DistributionClassification(
        dist_family="unknown",
        tail_class="infinite_variance_candidate" if infinite else "heavy_tail" if alpha and alpha < 4 else "moderate_tail",
        alpha_estimate=alpha,
        stationarity_class=stationarity_class,
        dependence_class="undetermined",
        fit_quality="medium",
        confidence_score=0.65,
        warning_flags=["gaussian_disabled"] if infinite else [],
    )


def run_csv_workflow(csv_path: str, columns: list[str] | None = None) -> OutputEnvelope:
    nd, scaled_df, stationarity = normalize_csv(csv_path)
    if columns:
        scaled_df = scaled_df[[c for c in columns if c in scaled_df.columns]]

    cache_hash = build_cache_hash(nd.dataset_id, nd.transform_history, {"columns": columns})
    cached = CACHE.get(cache_hash)
    if cached:
        return cached

    state = AnalysisState(
        selected_variables=scaled_df.columns.tolist(),
        preprocessing_config={"scaler": "median_mad"},
        tail_settings={"estimators": ["hill", "pickands"], "infinite_variance_threshold": 2.0},
        dependency_settings={"families": ["archimedean", "t-copula"]},
        simulation_params={"mu": 0.05, "sigma": 0.2, "s0": 100.0, "horizon_days": 252, "paths": 100000, "chunk_size": 10000},
        cache_hash=cache_hash,
        current_stage="analysis",
    )

    tail = scan_tail(scaled_df, k=25, threshold=2.0)
    dep = map_dependencies(scaled_df)

    labels: list[DistributionClassification] = []
    for col in scaled_df.select_dtypes(include=["number"]).columns:
        alpha = tail.get(col, {}).get("alpha_estimate")
        st = stationarity.get(col, {}).get("stationarity_class", "undetermined")
        labels.append(_classify(alpha if isinstance(alpha, float) else None, st))

    sim_events: list[dict[str, Any]] = []
    sim_gen = simulate_gbm(mu=0.05, sigma=0.2, s0=100.0, horizon_days=252, paths=100000, chunk_size=10000)
    terminals = None
    try:
        while True:
            evt = next(sim_gen)
            sim_events.append(evt)
    except StopIteration as end:
        terminals = end.value

    if terminals is None:
        terminals = np.array([])

    kpis = {
        "prob_gt_5sigma_event": float(np.mean(terminals > (100.0 * np.exp(5 * 0.2 / np.sqrt(252))))) if len(terminals) else 0.0,
        "infinite_variance_columns": [c for c, t in tail.items() if t.get("infinite_variance_flag")],
        "gaussian_enabled": not any(t.get("infinite_variance_flag") for t in tail.values()),
    }

    tail_rows = [
        [col, vals.get("hill_alpha"), vals.get("pickands_alpha"), vals.get("alpha_estimate"), vals.get("infinite_variance_flag")]
        for col, vals in tail.items()
    ]
    tail_table_text = tabulate(
        tail_rows,
        headers=["column", "hill_alpha", "pickands_alpha", "alpha_estimate", "infinite_variance"],
        tablefmt="github",
        floatfmt=".4f",
    )

    tables = [
        {
            "name": "tail_scan",
            "headers": ["column", "hill_alpha", "pickands_alpha", "alpha_estimate", "infinite_variance"],
            "rows": tail_rows,
            "rendered": tail_table_text,
        }
    ]

    out = OutputEnvelope(
        tables=tables,
        charts_meta=[{"name": "dependency_heatmap", "payload": dep}],
        kpis=kpis,
        classification_labels=labels,
        next_step_recommendations=[
            {"action": "run_dependency_deep_dive", "reason": "Inspect tail dependence hotspots"},
            {"action": "run_stress_simulation", "reason": "Quantify adverse scenario probabilities"},
        ],
        execution_progress={"events": sim_events[-5:], "final_stage": state.current_stage},
    )
    CACHE.set(cache_hash, out)
    return out
