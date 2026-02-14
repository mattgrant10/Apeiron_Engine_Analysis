from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import get_orchestrator
from usdems_orchestration import PipelineOrchestrator

router = APIRouter(prefix="/simulation", tags=["simulation"])


class PreviewUpdateRequest(BaseModel):
    mu: float
    sigma: float


@router.post("/{run_id}/preview/init")
def preview_init(run_id: str, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.simulation_preview_init(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc


@router.post("/{run_id}/preview/update")
def preview_update(run_id: str, payload: PreviewUpdateRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.simulation_preview_update(run_id, payload.mu, payload.sigma)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc


@router.post("/{run_id}/full/run")
def full_run(run_id: str, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.simulation_full_run(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc


@router.get("/{run_id}/full/results")
def full_results(run_id: str, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.simulation_full_results(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc
