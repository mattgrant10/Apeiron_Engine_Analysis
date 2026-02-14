from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

import numpy as np
import pandas as pd

from usdems_core.contracts import (
    AnalysisState,
    ChartSpec,
    DependencySettings,
    DistributionClassification,
    ExecutionProgressSummary,
    GatingDecisions,
    NextStep,
    OutputEnvelope,
    PipelineStage,
    PreprocessConfig,
    SimulationParams,
    TablePayload,
    TailSettings,
)
from usdems_core.events import ProgressEvent
from usdems_core.hashing import build_cache_hash
from usdems_dependence import map_dependence
from usdems_ingest import (
    fingerprint_dataframe,
    load_from_api_records,
    load_from_csv,
    load_from_parquet,
    load_from_sqlite,
)
from usdems_normalizer import normalize_dataframe
from usdems_orchestration.state_machine import assert_transition
from usdems_simulation import init_preview_noise, run_chunked_simulation, update_preview_paths
from usdems_tail import scan_tails


ALGORITHM_VERSIONS = {
    "normalizer": "v1",
    "tail.hill": "v1",
    "tail.pickands": "v1",
    "dependence": "v1",
    "simulation": "v1",
}


@dataclass(slots=True)
class DatasetRecord:
    dataset_id: str
    source_type: str
    df: pd.DataFrame
    profile: dict


@dataclass(slots=True)
class RunRecord:
    run_id: str
    state: AnalysisState
    envelope: OutputEnvelope
    events: list[ProgressEvent] = field(default_factory=list)
    preview_noise: np.ndarray | None = None
    simulation_summary: dict | None = None


class PipelineOrchestrator:
    def __init__(self) -> None:
        self.datasets: dict[str, DatasetRecord] = {}
        self.runs: dict[str, RunRecord] = {}
        self.cache: dict[str, OutputEnvelope] = {}

    def _emit(self, events: list[ProgressEvent], run_id: str, event: str, stage: PipelineStage, overall: float, percent: float | None = None, message: str | None = None) -> None:
        events.append(
            ProgressEvent(
                run_id=run_id,
                event=event,  # type: ignore[arg-type]
                stage=stage,
                timestamp=datetime.utcnow(),
                overall_percent=overall,
                percent=percent,
                message=message,
            )
        )

    def ingest_csv(self, path: str, dataset_id: str | None = None) -> str:
        df = load_from_csv(path)
        did = dataset_id or f"csv-{uuid4().hex[:8]}"
        self.datasets[did] = DatasetRecord(did, "csv", df, self._profile(df))
        return did

    def ingest_parquet(self, path: str, dataset_id: str | None = None) -> str:
        df = load_from_parquet(path)
        did = dataset_id or f"parquet-{uuid4().hex[:8]}"
        self.datasets[did] = DatasetRecord(did, "parquet", df, self._profile(df))
        return did

    def ingest_sql(self, sqlite_path: str, query: str, dataset_id: str | None = None) -> str:
        df = load_from_sqlite(sqlite_path, query)
        did = dataset_id or f"sql-{uuid4().hex[:8]}"
        self.datasets[did] = DatasetRecord(did, "sql", df, self._profile(df))
        return did

    def ingest_api(self, records: list[dict], dataset_id: str | None = None) -> str:
        df = load_from_api_records(records)
        did = dataset_id or f"api-{uuid4().hex[:8]}"
        self.datasets[did] = DatasetRecord(did, "api", df, self._profile(df))
        return did

    def list_datasets(self) -> list[dict]:
        return [{"dataset_id": d.dataset_id, "source_type": d.source_type, **d.profile} for d in self.datasets.values()]

    def get_dataset_profile(self, dataset_id: str) -> dict:
        if dataset_id not in self.datasets:
            raise KeyError(dataset_id)
        d = self.datasets[dataset_id]
        return {"dataset_id": d.dataset_id, "source_type": d.source_type, **d.profile}

    def _profile(self, df: pd.DataFrame) -> dict:
        return {
            "rows": int(len(df)),
            "columns": list(df.columns),
            "missing_rate": float(df.isna().mean().mean()) if len(df) else 0.0,
            "dataset_fingerprint": fingerprint_dataframe(df),
        }

    def run_analysis(
        self,
        dataset_id: str,
        selected_variables: list[str] | None = None,
        preprocess_config: PreprocessConfig | None = None,
        tail_settings: TailSettings | None = None,
        dependency_settings: DependencySettings | None = None,
        simulation_params: SimulationParams | None = None,
    ) -> tuple[str, str]:
        if dataset_id not in self.datasets:
            raise KeyError(dataset_id)

        record = self.datasets[dataset_id]
        run_id = uuid4().hex
        events: list[ProgressEvent] = []

        preprocess_config = preprocess_config or PreprocessConfig()
        tail_settings = tail_settings or TailSettings()
        dependency_settings = dependency_settings or DependencySettings()
        simulation_params = simulation_params or SimulationParams()

        dataset_fp = fingerprint_dataframe(record.df)
        cache_hash = build_cache_hash(
            dataset_fingerprint=dataset_fp,
            preprocess_config=preprocess_config.model_dump(),
            tail_settings=tail_settings.model_dump(),
            dependency_settings=dependency_settings.model_dump(),
            simulation_params=simulation_params.model_dump(),
            algorithm_versions=ALGORITHM_VERSIONS,
        )

        if cache_hash in self.cache:
            cached_env = self.cache[cache_hash]
            state = AnalysisState(
                run_id=run_id,
                dataset_fingerprint=dataset_fp,
                selected_variables=selected_variables or list(record.df.columns),
                preprocessing_config=preprocess_config,
                tail_settings=tail_settings,
                dependency_settings=dependency_settings,
                simulation_params=simulation_params,
                gating=GatingDecisions(),
                cache_hash=cache_hash,
                current_stage=PipelineStage.COMPLETE,
                created_at=datetime.utcnow(),
            )
            env = cached_env.model_copy(update={"run_id": run_id, "cache_hash": cache_hash})
            rr = RunRecord(run_id=run_id, state=state, envelope=env, events=events)
            self.runs[run_id] = rr
            return run_id, cache_hash

        df = record.df.copy()
        if selected_variables:
            df = df[[c for c in selected_variables if c in df.columns]]

        current = PipelineStage.INGEST
        self._emit(events, run_id, "stage_start", current, 2.0)

        assert_transition(current, PipelineStage.NORMALIZE)
        current = PipelineStage.NORMALIZE
        self._emit(events, run_id, "stage_start", current, 10.0)
        norm_out = normalize_dataframe(df, dataset_id=dataset_id, source_type=record.source_type)

        assert_transition(current, PipelineStage.STATIONARITY)
        current = PipelineStage.STATIONARITY
        self._emit(events, run_id, "stage_complete", current, 25.0)

        assert_transition(current, PipelineStage.TAIL_SCAN)
        current = PipelineStage.TAIL_SCAN
        self._emit(events, run_id, "stage_start", current, 35.0)
        tail_res = scan_tails(norm_out.normalized_df, threshold=tail_settings.infinite_variance_threshold)

        assert_transition(current, PipelineStage.DEPENDENCE)
        current = PipelineStage.DEPENDENCE
        self._emit(events, run_id, "stage_start", current, 55.0)
        dep_res = map_dependence(
            norm_out.normalized_df,
            tail_threshold=dependency_settings.tail_threshold,
            excess_threshold=dependency_settings.excess_threshold,
        )

        alpha_candidates = [
            x
            for t in tail_res.values()
            for x in [t.alpha_left, t.alpha_right]
            if x is not None and np.isfinite(x)
        ]
        alpha_min = float(min(alpha_candidates)) if alpha_candidates else 2.1
        gaussian_disabled = alpha_min < tail_settings.infinite_variance_threshold

        gating = GatingDecisions(
            gaussian_models_disabled=gaussian_disabled,
            primary_dependence_metric="tail",
            selected_noise_family="alpha_stable" if gaussian_disabled else "gaussian",
        )

        labels: list[DistributionClassification] = []
        for col, t in tail_res.items():
            st = norm_out.stationarity.get(col, {}).get("stationarity_class", "undetermined")
            labels.append(
                DistributionClassification(
                    variable=col,
                    dist_family="unknown",
                    tail_class="infinite_variance_candidate" if t.infinite_variance_candidate else "heavy_tail",
                    alpha_estimate=t.alpha_right,
                    stationarity_class=str(st),
                    dependence_class="tail_dependent",
                    fit_quality="medium" if t.stability_score > 0.5 else "low",
                    confidence_score=float(np.clip(t.stability_score, 0.0, 1.0)),
                    warning_flags=["gaussian_disabled"] if t.infinite_variance_candidate else [],
                )
            )

        station_rows = [[k, v.get("adf_pvalue"), v.get("kpss_pvalue"), v.get("stationarity_class")] for k, v in norm_out.stationarity.items()]
        tail_rows = [
            [k, v.alpha_hat_hill, v.alpha_hat_pickands, v.alpha_right, v.alpha_left, v.k_selected, v.infinite_variance_candidate]
            for k, v in tail_res.items()
        ]

        td_rows: list[list] = []
        for a, row in dep_res.lambda_u_matrix.items():
            for b, lu in row.items():
                ll = dep_res.lambda_l_matrix[a][b]
                flag = dep_res.contagion_flag_mask[a][b]
                td_rows.append([a, b, lu, ll, flag])

        kpis = {
            "gaussian_enabled": not gaussian_disabled,
            "alpha_min": alpha_min,
            "cache_hit": False,
            "dataset_fingerprint": dataset_fp,
        }

        env = OutputEnvelope(
            run_id=run_id,
            cache_hash=cache_hash,
            kpis=kpis,
            tables=[
                TablePayload(table_id="stationarity", title="Stationarity", headers=["variable", "adf_p", "kpss_p", "class"], rows=station_rows),
                TablePayload(table_id="tail", title="Tail Index Estimates", headers=["variable", "alpha_hill", "alpha_pickands", "alpha_right", "alpha_left", "k", "infinite_variance"], rows=tail_rows),
                TablePayload(table_id="dependence_tail", title="Tail Dependence", headers=["var_a", "var_b", "lambda_u", "lambda_l", "contagion_flag"], rows=td_rows),
            ],
            charts_meta=[
                ChartSpec(schema_version="1.0", chart_id="tail_heatmap", chart_type="heatmap", payload={"lambda_u": dep_res.lambda_u_matrix, "lambda_l": dep_res.lambda_l_matrix, "flag_mask": dep_res.contagion_flag_mask}),
                ChartSpec(schema_version="1.0", chart_id="tail_profile", chart_type="line", payload={"tail_rows": tail_rows}),
            ],
            classification_labels=labels,
            next_step_recommendations=[
                NextStep(action="open_dependency_panel", reason="tail dependence computed"),
                NextStep(action="run_simulation_preview", reason="interactive slider mode available"),
            ],
            execution_progress=ExecutionProgressSummary(
                completed_stages=[PipelineStage.INGEST, PipelineStage.NORMALIZE, PipelineStage.STATIONARITY, PipelineStage.TAIL_SCAN, PipelineStage.DEPENDENCE],
                latest_event=events[-1].model_dump() if events else {},
                cache_hit=False,
            ),
        )

        state = AnalysisState(
            run_id=run_id,
            dataset_fingerprint=dataset_fp,
            selected_variables=selected_variables or list(df.columns),
            preprocessing_config=preprocess_config,
            tail_settings=tail_settings,
            dependency_settings=dependency_settings,
            simulation_params=simulation_params,
            gating=gating,
            cache_hash=cache_hash,
            current_stage=PipelineStage.COMPLETE,
            created_at=datetime.utcnow(),
        )

        self._emit(events, run_id, "stage_complete", PipelineStage.COMPLETE, 100.0)

        rr = RunRecord(run_id=run_id, state=state, envelope=env, events=events)
        self.runs[run_id] = rr
        self.cache[cache_hash] = env
        return run_id, cache_hash

    def get_results(self, run_id: str) -> OutputEnvelope:
        return self.runs[run_id].envelope

    def get_table(self, run_id: str, table_id: str, offset: int = 0, limit: int = 200) -> TablePayload:
        env = self.runs[run_id].envelope
        for t in env.tables:
            if t.table_id == table_id:
                return TablePayload(table_id=t.table_id, title=t.title, headers=t.headers, rows=t.rows[offset : offset + limit])
        raise KeyError(table_id)

    def drilldown(self, run_id: str, variable: str, quantile: float = 0.99, side: str = "right") -> list[dict]:
        state = self.runs[run_id].state
        dataset = next((d for d in self.datasets.values() if d.profile["dataset_fingerprint"] == state.dataset_fingerprint), None)
        if dataset is None or variable not in dataset.df.columns:
            return []
        series = dataset.df[variable].dropna()
        cutoff = float(series.quantile(quantile))
        if side == "left":
            points = dataset.df[dataset.df[variable] <= cutoff]
        else:
            points = dataset.df[dataset.df[variable] >= cutoff]
        return points.head(500).to_dict(orient="records")

    def simulation_preview_init(self, run_id: str) -> dict:
        rr = self.runs[run_id]
        params = rr.state.simulation_params
        base = init_preview_noise(params.horizon_steps, params.preview_paths)
        rr.preview_noise = base
        return {"run_id": run_id, "preview_paths": params.preview_paths, "steps": params.horizon_steps}

    def simulation_preview_update(self, run_id: str, mu: float, sigma: float) -> dict:
        rr = self.runs[run_id]
        if rr.preview_noise is None:
            self.simulation_preview_init(run_id)
        params = rr.state.simulation_params
        paths = update_preview_paths(rr.preview_noise, mu=mu, sigma=sigma, s0=params.s0, dt=params.dt)
        return {
            "chart_id": "sim_preview",
            "schema_version": "1.0",
            "sampled_paths": paths[:, :200].T.tolist(),
        }

    def simulation_full_run(self, run_id: str) -> dict:
        rr = self.runs[run_id]
        params = rr.state.simulation_params
        threshold = float(params.s0 * np.exp(5.0 * params.sigma / np.sqrt(252.0)))

        progress_events: list[dict] = []

        def _cb(evt: dict) -> None:
            progress_events.append(evt)
            self._emit(rr.events, run_id, "stage_progress", PipelineStage.SIMULATE, float(evt.get("overall_percent", 90.0)), percent=float(evt.get("percent", 0.0)))

        summary = run_chunked_simulation(
            mu=params.mu,
            sigma=params.sigma,
            s0=params.s0,
            horizon_steps=params.horizon_steps,
            dt=params.dt,
            paths=params.paths,
            chunk_size_paths=params.chunk_size_paths,
            innovation_family=rr.state.gating.selected_noise_family,
            threshold=threshold,
            progress_cb=_cb,
            alpha=max(min(rr.envelope.kpis.get("alpha_min", 1.7), 1.99), 0.25),
        )

        rr.simulation_summary = {
            "innovation_family": summary.innovation_family,
            "quantiles": summary.quantiles,
            "prob_gt_5sigma_event": summary.prob_gt_threshold,
            "sampled_paths": summary.sampled_paths[:200],
            "events": progress_events,
        }

        rr.envelope.kpis["prob_gt_5sigma_event"] = summary.prob_gt_threshold
        return rr.simulation_summary

    def simulation_full_results(self, run_id: str) -> dict:
        return self.runs[run_id].simulation_summary or {}

    def get_progress_events(self, run_id: str) -> list[dict]:
        return [e.model_dump(mode="json") for e in self.runs[run_id].events]
