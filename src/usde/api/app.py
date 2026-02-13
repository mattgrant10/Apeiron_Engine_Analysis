from __future__ import annotations

from fastapi import FastAPI

from usde.api.routes.analysis import router as analysis_router
from usde.api.routes.health import router as health_router

app = FastAPI(title="USDE Suite", version="0.1.0")
app.include_router(health_router)
app.include_router(analysis_router)
