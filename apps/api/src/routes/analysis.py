from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import get_orchestrator
from usdems_core.contracts import DependencySettings, PreprocessConfig, SimulationParams, TailSettings
from usdems_orchestration import PipelineOrchestrator

router = APIRouter(prefix="/analysis", tags=["analysis"])


class RunAnalysisRequest(BaseModel):
    dataset_id: str
    selected_variables: list[str] | None = None
    preprocess_config: PreprocessConfig | None = None
    tail_settings: TailSettings | None = None
    dependency_settings: DependencySettings | None = None
    simulation_params: SimulationParams | None = None


class DrilldownRequest(BaseModel):
    variable: str
    quantile: float = 0.99
    side: str = "right"


@router.post("/run")
def run_analysis(payload: RunAnalysisRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict[str, str]:
    try:
        run_id, cache_hash = orch.run_analysis(
            dataset_id=payload.dataset_id,
            selected_variables=payload.selected_variables,
            preprocess_config=payload.preprocess_config,
            tail_settings=payload.tail_settings,
            dependency_settings=payload.dependency_settings,
            simulation_params=payload.simulation_params,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown dataset_id: {payload.dataset_id}") from exc
    return {"run_id": run_id, "cache_hash": cache_hash}


@router.get("/{run_id}/results")
def results(run_id: str, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.get_results(run_id).model_dump(mode="json")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc


@router.get("/{run_id}/tables/{table_id}")
def table(run_id: str, table_id: str, offset: int = 0, limit: int = 200, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.get_table(run_id, table_id, offset=offset, limit=limit).model_dump(mode="json")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id/table_id: {run_id}/{table_id}") from exc


@router.post("/{run_id}/drilldown")
def drilldown(run_id: str, payload: DrilldownRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        rows = orch.drilldown(run_id, payload.variable, payload.quantile, payload.side)
        return {"run_id": run_id, "rows": rows}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown run_id: {run_id}") from exc
