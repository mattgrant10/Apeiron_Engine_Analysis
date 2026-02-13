from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from typing import Any


class LRUCache:
    def __init__(self, max_size: int = 128) -> None:
        self.max_size = max_size
        self._store: OrderedDict[str, Any] = OrderedDict()

    def get(self, key: str) -> Any | None:
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value
        self._store.move_to_end(key)
        if len(self._store) > self.max_size:
            self._store.popitem(last=False)


def build_cache_hash(dataset_fingerprint: str, transform_history: list[dict[str, Any]], config: dict[str, Any]) -> str:
    payload = {
        "dataset": dataset_fingerprint,
        "transforms": transform_history,
        "config": config,
    }
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
