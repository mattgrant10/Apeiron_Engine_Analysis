from __future__ import annotations

import hashlib
import json
from typing import Any


def deterministic_hash(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_cache_hash(
    dataset_fingerprint: str,
    preprocess_config: dict[str, Any],
    tail_settings: dict[str, Any],
    dependency_settings: dict[str, Any],
    simulation_params: dict[str, Any],
    algorithm_versions: dict[str, str],
) -> str:
    h_data = deterministic_hash({"dataset_fingerprint": dataset_fingerprint})
    h_cfg = deterministic_hash(
        {
            "preprocess": preprocess_config,
            "tail": tail_settings,
            "dependence": dependency_settings,
            "simulation": simulation_params,
        }
    )
    return deterministic_hash({"h_data": h_data, "h_cfg": h_cfg, "algorithm_versions": algorithm_versions})
