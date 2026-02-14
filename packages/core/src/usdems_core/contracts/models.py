from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class FeatureType(str, Enum):
    CONTINUOUS = "continuous"
    COUNT = "count"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"


class PipelineStage(str, Enum):
    INGEST = "ingest"
    NORMALIZE = "normalize"
    STATIONARITY = "stationarity"
    TAIL_SCAN = "tail_scan"
    DEPENDENCE = "dependence"
    SIMULATE = "simulate"
    COMPLETE = "complete"
    ERROR = "error"


class TimeIndexMeta(BaseModel):
    column: str | None = None
    frequency: str | None = None
    timezone: str | None = None
    is_monotonic: bool = False


class MissingnessProfile(BaseModel):
    per_column_rate: dict[str, float] = Field(default_factory=dict)
    overall_rate: float = 0.0


class TransformRecord(BaseModel):
    name: str
    column: str
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str
    reversible: bool


class StorageRef(BaseModel):
    kind: Literal["memory", "file", "db"]
    locator: str


class NormalizedDataset(BaseModel):
    dataset_id: str
    dataset_fingerprint: str
    source_type: Literal["csv", "parquet", "sql", "api"]

    schema_map: dict[str, str]
    feature_types: dict[str, FeatureType]
    time_index_meta: TimeIndexMeta | None = None

    missingness_profile: MissingnessProfile
    quality_flags: list[str] = Field(default_factory=list)
    transform_history: list[TransformRecord] = Field(default_factory=list)

    storage_ref: StorageRef


class PreprocessConfig(BaseModel):
    significance_level: float = 0.05
    robust_scale_epsilon: float = 1e-8


class TailSettings(BaseModel):
    hill_k_min_fraction: float = 0.01
    hill_k_max_fraction: float = 0.2
    infinite_variance_threshold: float = 2.0


class DependencySettings(BaseModel):
    tail_threshold: float = 0.2
    excess_threshold: float = 0.1


class SimulationParams(BaseModel):
    horizon_steps: int = 252
    dt: float = 1.0 / 252.0
    paths: int = 1_000_000
    chunk_size_paths: int = 100_000
    mu: float = 0.05
    sigma: float = 0.2
    s0: float = 100.0
    preview_paths: int = 50_000


class GatingDecisions(BaseModel):
    gaussian_models_disabled: bool = False
    primary_dependence_metric: Literal["tail", "pearson_reference"] = "tail"
    selected_noise_family: Literal["gaussian", "student_t", "alpha_stable"] = "gaussian"


class AnalysisState(BaseModel):
    run_id: str
    dataset_fingerprint: str
    selected_variables: list[str]

    preprocessing_config: PreprocessConfig
    tail_settings: TailSettings
    dependency_settings: DependencySettings
    simulation_params: SimulationParams

    gating: GatingDecisions
    cache_hash: str

    current_stage: PipelineStage
    created_at: datetime


class TablePayload(BaseModel):
    table_id: str
    title: str
    headers: list[str]
    rows: list[list[Any]]


class ChartSpec(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    chart_id: str
    chart_type: str
    payload: dict[str, Any]


class DistributionClassification(BaseModel):
    variable: str
    dist_family: str
    tail_class: str
    alpha_estimate: float | None = None
    stationarity_class: str
    dependence_class: str
    fit_quality: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    warning_flags: list[str] = Field(default_factory=list)


class NextStep(BaseModel):
    action: str
    reason: str


class ExecutionProgressSummary(BaseModel):
    completed_stages: list[PipelineStage] = Field(default_factory=list)
    latest_event: dict[str, Any] = Field(default_factory=dict)
    cache_hit: bool = False


class OutputEnvelope(BaseModel):
    run_id: str
    cache_hash: str

    kpis: dict[str, float | str | bool | list[str]]
    tables: list[TablePayload]
    charts_meta: list[ChartSpec]

    classification_labels: list[DistributionClassification]
    next_step_recommendations: list[NextStep]
    execution_progress: ExecutionProgressSummary
