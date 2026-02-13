from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ProgressEvent(BaseModel):
    event: Literal["stage_start", "stage_progress", "stage_complete", "stage_error"]
    stage: str
    overall_percent: float
    percent: float | None = None
    eta_seconds: float | None = None
    duration_ms: int | None = None
    error_code: str | None = None
    message: str | None = None
    timestamp: float | None = None
