from __future__ import annotations

import math
from typing import Generator

import numpy as np
from tqdm import tqdm


def simulate_gbm(
    mu: float,
    sigma: float,
    s0: float,
    horizon_days: int,
    paths: int,
    chunk_size: int,
) -> Generator[dict[str, object], None, np.ndarray]:
    dt = 1.0 / 252.0
    steps = horizon_days
    n_chunks = math.ceil(paths / chunk_size)
    terminals = np.empty(paths, dtype=float)

    idx = 0
    for c in tqdm(range(n_chunks), desc="Simulation", unit="chunk"):
        size = min(chunk_size, paths - idx)
        z = np.random.normal(0.0, 1.0, size=(steps, size))
        increments = (mu - 0.5 * sigma * sigma) * dt + sigma * np.sqrt(dt) * z
        terminal = s0 * np.exp(np.sum(increments, axis=0))
        terminals[idx : idx + size] = terminal
        idx += size

        yield {
            "event": "stage_progress",
            "stage": "simulation",
            "percent": float((c + 1) / n_chunks * 100.0),
            "overall_percent": float((c + 1) / n_chunks * 100.0),
            "eta_seconds": None,
        }

    return terminals
