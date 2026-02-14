from __future__ import annotations

from fastapi import FastAPI

from routes.analysis import router as analysis_router
from routes.datasets import router as datasets_router
from routes.simulation import router as simulation_router
from routes.ws_progress import router as ws_router
from settings import settings

app = FastAPI(title=settings.app_name, version="0.2.0")
app.include_router(datasets_router)
app.include_router(analysis_router)
app.include_router(simulation_router)
app.include_router(ws_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
