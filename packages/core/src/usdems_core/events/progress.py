from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from usdems_core.contracts.models import PipelineStage


class ProgressEvent(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    run_id: str
    event: Literal["stage_start", "stage_progress", "stage_complete", "stage_error"]
    stage: PipelineStage
    timestamp: datetime

    percent: float | None = None
    overall_percent: float
    eta_seconds: float | None = None

    duration_ms: int | None = None
    error_code: str | None = None
    message: str | None = None
