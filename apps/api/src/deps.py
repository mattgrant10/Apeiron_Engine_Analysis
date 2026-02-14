from __future__ import annotations

from functools import lru_cache

from usdems_orchestration import PipelineOrchestrator


@lru_cache(maxsize=1)
def get_orchestrator() -> PipelineOrchestrator:
    return PipelineOrchestrator()
