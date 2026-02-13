from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class NormalizedDataset(BaseModel):
    dataset_id: str
    source_type: Literal["csv", "parquet", "sql", "api"]
    schema_map: dict[str, str]
    feature_types: dict[str, str]
    missingness_profile: dict[str, float]
    time_index_meta: dict[str, Any] = Field(default_factory=dict)
    transform_history: list[dict[str, Any]] = Field(default_factory=list)
    quality_flags: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)


class DistributionClassification(BaseModel):
    dist_family: str
    tail_class: str
    alpha_estimate: float | None = None
    stationarity_class: str
    dependence_class: str
    fit_quality: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    warning_flags: list[str] = Field(default_factory=list)


class OutputEnvelope(BaseModel):
    tables: list[dict[str, Any]]
    charts_meta: list[dict[str, Any]]
    kpis: dict[str, Any]
    classification_labels: list[DistributionClassification]
    next_step_recommendations: list[dict[str, Any]]
    execution_progress: dict[str, Any]
