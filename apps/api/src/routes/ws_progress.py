from __future__ import annotations

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from deps import get_orchestrator
from usdems_orchestration import PipelineOrchestrator

router = APIRouter(tags=["ws"])


@router.websocket("/ws/progress/{run_id}")
async def ws_progress(run_id: str, ws: WebSocket, orch: PipelineOrchestrator = Depends(get_orchestrator)) -> None:
    await ws.accept()
    try:
        for evt in orch.get_progress_events(run_id):
            await ws.send_json(evt)
    except WebSocketDisconnect:
        return
