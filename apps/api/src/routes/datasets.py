from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import get_orchestrator
from usdems_orchestration import PipelineOrchestrator

router = APIRouter(prefix="/datasets", tags=["datasets"])


class UploadDatasetRequest(BaseModel):
    path: str
    source_type: str
    dataset_id: str | None = None


class IngestSQLRequest(BaseModel):
    sqlite_path: str
    query: str
    dataset_id: str | None = None


class IngestAPIRequest(BaseModel):
    records: list[dict[str, Any]]
    dataset_id: str | None = None


@router.post("/upload")
def upload_dataset(payload: UploadDatasetRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict[str, str]:
    if payload.source_type == "csv":
        did = orch.ingest_csv(payload.path, payload.dataset_id)
    elif payload.source_type == "parquet":
        did = orch.ingest_parquet(payload.path, payload.dataset_id)
    else:
        raise HTTPException(status_code=400, detail="source_type must be csv or parquet for /upload")
    return {"dataset_id": did}


@router.post("/ingest/sql")
def ingest_sql(payload: IngestSQLRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict[str, str]:
    did = orch.ingest_sql(payload.sqlite_path, payload.query, payload.dataset_id)
    return {"dataset_id": did}


@router.post("/ingest/api")
def ingest_api(payload: IngestAPIRequest, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict[str, str]:
    did = orch.ingest_api(payload.records, payload.dataset_id)
    return {"dataset_id": did}


@router.get("/{dataset_id}/profile")
def dataset_profile(dataset_id: str, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> dict:
    try:
        return orch.get_dataset_profile(dataset_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"unknown dataset_id: {dataset_id}") from exc


@router.get("")
def list_datasets(orch: PipelineOrchestrator = Depends(get_orchestrator)) -> list[dict]:
    return orch.list_datasets()
