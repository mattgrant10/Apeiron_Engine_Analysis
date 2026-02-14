from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from usde.services.workflow import run_workflow

router = APIRouter(prefix="/analysis", tags=["analysis"])


class AnalyzeRequest(BaseModel):
    source_type: str
    source: str | None = None
    columns: list[str] | None = None
    records: list[dict[str, Any]] | None = None
    query: str | None = None


@router.post("/run")
def analyze(payload: AnalyzeRequest) -> dict:
    try:
        out = run_workflow(
            source_type=payload.source_type,  # type: ignore[arg-type]
            source=payload.source,
            columns=payload.columns,
            records=payload.records,
            query=payload.query,
        )
        return out.model_dump()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"analysis_failed: {exc}") from exc


@router.websocket("/progress")
async def analysis_progress(ws: WebSocket) -> None:
    await ws.accept()
    try:
        await ws.send_json({"event": "stage_start", "stage": "analysis", "overall_percent": 0.0})
        await ws.send_json({"event": "stage_progress", "stage": "normalization", "overall_percent": 25.0, "percent": 25.0})
        await ws.send_json({"event": "stage_progress", "stage": "tail_scan", "overall_percent": 60.0, "percent": 60.0})
        await ws.send_json({"event": "stage_progress", "stage": "simulation", "overall_percent": 90.0, "percent": 90.0})
        await ws.send_json({"event": "stage_complete", "stage": "analysis", "overall_percent": 100.0})
    except WebSocketDisconnect:
        return
