from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from usdems_simulation.backends import CPUBackend, TensorBackend, choose_backend

ProgressCB = Callable[[dict[str, float | str | None]], None]


@dataclass(slots=True)
class SimulationSummary:
    innovation_family: str
    quantiles: dict[str, float]
    prob_gt_threshold: float
    sampled_paths: list[list[float]]


def _alpha_stable_samples(alpha: float, beta: float, size: tuple[int, ...], rng: np.random.Generator) -> np.ndarray:
    # Chambers-Mallows-Stuck for symmetric/asymmetric alpha-stable sampling.
    u = rng.uniform(-np.pi / 2.0, np.pi / 2.0, size=size)
    w = rng.exponential(1.0, size=size)
    alpha = float(np.clip(alpha, 0.2, 1.99))
    if abs(alpha - 1.0) > 1e-6:
        part1 = np.sin(alpha * (u + beta)) / (np.cos(u) ** (1.0 / alpha))
        part2 = (np.cos(u - alpha * (u + beta)) / w) ** ((1.0 - alpha) / alpha)
        return part1 * part2
    return (2.0 / np.pi) * ((np.pi / 2 + beta * u) * np.tan(u) - beta * np.log((np.pi / 2 * w * np.cos(u)) / (np.pi / 2 + beta * u)))


def sample_innovations(
    family: str,
    shape: tuple[int, int],
    seed: int | None = None,
    student_df: float = 5.0,
    alpha: float = 1.7,
    beta: float = 0.0,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if family == "gaussian":
        return rng.normal(0.0, 1.0, size=shape)
    if family == "student_t":
        return rng.standard_t(df=student_df, size=shape)
    if family == "alpha_stable":
        return _alpha_stable_samples(alpha=alpha, beta=beta, size=shape, rng=rng)
    raise ValueError(f"unsupported innovation family: {family}")


def init_preview_noise(steps: int, preview_paths: int, seed: int = 7) -> np.ndarray:
    return sample_innovations("gaussian", shape=(steps, preview_paths), seed=seed)


def update_preview_paths(base_noise: np.ndarray, mu: float, sigma: float, s0: float, dt: float) -> np.ndarray:
    increments = mu * dt + sigma * np.sqrt(dt) * base_noise
    return s0 + np.cumsum(increments, axis=0)


def run_chunked_simulation(
    mu: float,
    sigma: float,
    s0: float,
    horizon_steps: int,
    dt: float,
    paths: int,
    chunk_size_paths: int,
    innovation_family: str,
    threshold: float,
    progress_cb: ProgressCB | None = None,
    backend: TensorBackend | None = None,
    alpha: float = 1.7,
) -> SimulationSummary:
    backend = backend or choose_backend(prefer_mps=True)
    n_chunks = math.ceil(paths / chunk_size_paths)

    terminal_values: list[np.ndarray] = []
    sampled_paths: list[list[float]] = []

    for idx in range(n_chunks):
        size = min(chunk_size_paths, paths - idx * chunk_size_paths)
        if innovation_family == "gaussian" and not isinstance(backend, CPUBackend):
            z = backend.randn((horizon_steps, size))
            import torch

            increments = (mu - 0.5 * sigma * sigma) * dt + sigma * np.sqrt(dt) * z
            log_s = torch.cumsum(increments, dim=0)
            chunk_terminal = (s0 * torch.exp(log_s[-1])).detach().cpu().numpy()
        else:
            z = sample_innovations(innovation_family, shape=(horizon_steps, size), seed=idx + 17, alpha=alpha)
            increments = (mu - 0.5 * sigma * sigma) * dt + sigma * np.sqrt(dt) * z
            log_s = np.cumsum(increments, axis=0)
            chunk_terminal = s0 * np.exp(log_s[-1])

        terminal_values.append(chunk_terminal)

        if len(sampled_paths) < 1000:
            # keep a downsampled set of full paths for dashboard previews.
            keep = min(5, size)
            for p in range(keep):
                if innovation_family == "gaussian" and not isinstance(backend, CPUBackend):
                    pass
                sample_increments = increments[:, p]
                sample_path = (s0 * np.exp(np.cumsum(np.asarray(sample_increments), axis=0))).tolist()
                sampled_paths.append(sample_path)
                if len(sampled_paths) >= 1000:
                    break

        if progress_cb:
            progress_cb(
                {
                    "event": "stage_progress",
                    "stage": "simulate",
                    "percent": float((idx + 1) / n_chunks * 100.0),
                    "overall_percent": float((idx + 1) / n_chunks * 100.0),
                    "eta_seconds": None,
                }
            )

    terminal = np.concatenate(terminal_values) if terminal_values else np.array([])
    quantiles = {
        "q01": float(np.quantile(terminal, 0.01)) if len(terminal) else 0.0,
        "q05": float(np.quantile(terminal, 0.05)) if len(terminal) else 0.0,
        "q50": float(np.quantile(terminal, 0.50)) if len(terminal) else 0.0,
        "q95": float(np.quantile(terminal, 0.95)) if len(terminal) else 0.0,
        "q99": float(np.quantile(terminal, 0.99)) if len(terminal) else 0.0,
    }
    exceed = float(np.mean(terminal > threshold)) if len(terminal) else 0.0
    return SimulationSummary(
        innovation_family=innovation_family,
        quantiles=quantiles,
        prob_gt_threshold=exceed,
        sampled_paths=sampled_paths,
    )
