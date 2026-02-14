from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import numpy as np
from tabulate import tabulate

from usde.core.config import load_config
from usde.core.state import AnalysisState
from usde.models.contracts import DistributionClassification, OutputEnvelope
from usde.services.dependency_mapper import map_dependencies
from usde.services.ingestion import load_api_records, load_csv, load_parquet, load_sqlite
from usde.services.normalizer import normalize_dataframe
from usde.services.simulator import simulate_gbm
from usde.services.tail_scanner import scan_tail
from usde.utils.cache import LRUCache, build_cache_hash

CACHE = LRUCache(max_size=64)


def _classify(alpha: float | None, stationarity_class: str, dependence_strength: float) -> DistributionClassification:
    infinite = alpha is not None and alpha < 2.0
    if infinite:
        tail_class = "infinite_variance_candidate"
    elif alpha is not None and alpha < 4.0:
        tail_class = "heavy_tail"
    else:
        tail_class = "moderate_tail"

    dep_class = "tail_dependent" if dependence_strength > 0.12 else "weak"
    return DistributionClassification(
        dist_family="unknown",
        tail_class=tail_class,
        alpha_estimate=alpha,
        stationarity_class=stationarity_class,
        dependence_class=dep_class,
        fit_quality="medium",
        confidence_score=0.65,
        warning_flags=["gaussian_disabled"] if infinite else [],
    )


def _table(name: str, headers: list[str], rows: list[list[Any]]) -> dict[str, Any]:
    return {
        "name": name,
        "headers": headers,
        "rows": rows,
        "rendered": tabulate(rows, headers=headers, tablefmt="github", floatfmt=".4f"),
    }


def _load_by_source(
    source_type: Literal["csv", "parquet", "sql", "api"],
    source: str | None,
    records: list[dict[str, Any]] | None,
    query: str | None,
) -> tuple[str, Any]:
    if source_type == "csv":
        if not source:
            raise ValueError("source path is required for csv")
        return Path(source).stem, load_csv(source)

    if source_type == "parquet":
        if not source:
            raise ValueError("source path is required for parquet")
        return Path(source).stem, load_parquet(source)

    if source_type == "sql":
        if not source or not query:
            raise ValueError("sqlite source path and query are required for sql")
        return Path(source).stem, load_sqlite(query=query, sqlite_path=source)

    if source_type == "api":
        if records is None:
            raise ValueError("records are required for api source type")
        return "api_records", load_api_records(records)

    raise ValueError(f"unsupported source_type: {source_type}")


def run_workflow(
    source_type: Literal["csv", "parquet", "sql", "api"],
    source: str | None = None,
    columns: list[str] | None = None,
    records: list[dict[str, Any]] | None = None,
    query: str | None = None,
) -> OutputEnvelope:
    cfg = load_config()
    dataset_id, raw_df = _load_by_source(source_type, source, records, query)
    nd, scaled_df, stationarity = normalize_dataframe(raw_df, source_type=source_type, dataset_id=dataset_id)

    if columns:
        keep = [c for c in columns if c in scaled_df.columns]
        scaled_df = scaled_df[keep]

    cache_hash = build_cache_hash(nd.dataset_id, nd.transform_history, {"columns": columns, "source_type": source_type})
    cached = CACHE.get(cache_hash)
    if cached:
        return cached

    state = AnalysisState(
        selected_variables=scaled_df.columns.tolist(),
        preprocessing_config={"scaler": "median_mad"},
        tail_settings={"estimators": ["hill", "pickands"], "infinite_variance_threshold": cfg["analysis"]["infinite_variance_threshold"]},
        dependency_settings={"families": ["archimedean", "t-copula"]},
        simulation_params={
            "mu": 0.05,
            "sigma": 0.2,
            "s0": 100.0,
            "horizon_days": cfg["simulation"]["default_horizon_days"],
            "paths": cfg["simulation"]["default_paths"],
            "chunk_size": cfg["simulation"]["chunk_size_paths"],
        },
        cache_hash=cache_hash,
        current_stage="analysis",
    )

    tail = scan_tail(
        scaled_df,
        k=int(cfg["analysis"]["hill_top_k"]),
        threshold=float(cfg["analysis"]["infinite_variance_threshold"]),
    )
    dep = map_dependencies(scaled_df)

    td_map = dep.get("tail_dependence", {})
    dep_values = [v for inner in td_map.values() for v in inner.values() if isinstance(v, (int, float)) and v != 1.0]
    dep_strength = float(np.mean(dep_values)) if dep_values else 0.0

    labels: list[DistributionClassification] = []
    for col in scaled_df.select_dtypes(include=["number"]).columns:
        alpha = tail.get(col, {}).get("alpha_estimate")
        st = stationarity.get(col, {}).get("stationarity_class", "undetermined")
        labels.append(_classify(alpha if isinstance(alpha, float) else None, st, dep_strength))

    sim_events: list[dict[str, Any]] = []
    sim_gen = simulate_gbm(
        mu=state.simulation_params["mu"],
        sigma=state.simulation_params["sigma"],
        s0=state.simulation_params["s0"],
        horizon_days=state.simulation_params["horizon_days"],
        paths=state.simulation_params["paths"],
        chunk_size=state.simulation_params["chunk_size"],
    )
    terminals = None
    try:
        while True:
            evt = next(sim_gen)
            sim_events.append(evt)
    except StopIteration as end:
        terminals = end.value

    if terminals is None:
        terminals = np.array([])

    threshold_price = float(state.simulation_params["s0"] * np.exp(5 * state.simulation_params["sigma"] / np.sqrt(252)))
    kpis = {
        "prob_gt_5sigma_event": float(np.mean(terminals > threshold_price)) if len(terminals) else 0.0,
        "infinite_variance_columns": [c for c, t in tail.items() if t.get("infinite_variance_flag")],
        "gaussian_enabled": not any(t.get("infinite_variance_flag") for t in tail.values()),
        "mean_tail_dependence": dep_strength,
    }

    tail_rows = [
        [col, vals.get("hill_alpha"), vals.get("pickands_alpha"), vals.get("alpha_estimate"), vals.get("infinite_variance_flag")]
        for col, vals in tail.items()
    ]
    stationarity_rows = [
        [col, vals.get("adf_pvalue"), vals.get("kpss_pvalue"), vals.get("stationarity_class")]
        for col, vals in stationarity.items()
    ]

    dep_rows: list[list[Any]] = []
    for col, peers in td_map.items():
        for peer, coeff in peers.items():
            dep_rows.append([col, peer, coeff])

    kpi_rows = [[k, v] for k, v in kpis.items()]

    tables = [
        _table(
            "stationarity",
            ["column", "adf_pvalue", "kpss_pvalue", "stationarity_class"],
            stationarity_rows,
        ),
        _table(
            "tail_scan",
            ["column", "hill_alpha", "pickands_alpha", "alpha_estimate", "infinite_variance"],
            tail_rows,
        ),
        _table("tail_dependence", ["column", "peer", "tail_dependence"], dep_rows),
        _table("kpi_summary", ["metric", "value"], kpi_rows),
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
        execution_progress={"events": sim_events[-10:], "final_stage": state.current_stage, "cache_hash": state.cache_hash},
    )
    CACHE.set(cache_hash, out)
    return out


def run_csv_workflow(csv_path: str, columns: list[str] | None = None) -> OutputEnvelope:
    return run_workflow(source_type="csv", source=csv_path, columns=columns)
