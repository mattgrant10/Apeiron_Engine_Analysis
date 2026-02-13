from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AnalysisState:
    selected_variables: list[str]
    preprocessing_config: dict[str, Any]
    tail_settings: dict[str, Any]
    dependency_settings: dict[str, Any]
    simulation_params: dict[str, Any]
    cache_hash: str
    current_stage: str = "initialized"
    metadata: dict[str, Any] = field(default_factory=dict)
