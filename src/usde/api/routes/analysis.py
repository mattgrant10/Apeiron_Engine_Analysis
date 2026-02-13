from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from usde.services.workflow import run_csv_workflow

router = APIRouter(prefix="/analysis", tags=["analysis"])


class AnalyzeCSVRequest(BaseModel):
    csv_path: str
    columns: list[str] | None = None


@router.post("/csv")
def analyze_csv(payload: AnalyzeCSVRequest) -> dict:
    try:
        out = run_csv_workflow(payload.csv_path, payload.columns)
        return out.model_dump()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"analysis_failed: {exc}") from exc
