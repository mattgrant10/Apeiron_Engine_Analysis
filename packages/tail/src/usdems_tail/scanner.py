from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(slots=True)
class TailColumnResult:
    variable: str
    alpha_hat_hill: float | None
    alpha_hat_pickands: float | None
    alpha_right: float | None
    alpha_left: float | None
    k_selected: int | None
    stability_score: float
    agreement_diagnostic: float | None
    infinite_variance_candidate: bool


def _hill_alpha(sorted_desc: np.ndarray, k: int) -> float | None:
    if k < 3 or len(sorted_desc) <= k + 1:
        return None
    xk1 = sorted_desc[k]
    if xk1 <= 0:
        return None
    logs = np.log(sorted_desc[:k] / xk1)
    mean_log = float(np.mean(logs))
    if not np.isfinite(mean_log) or mean_log <= 0:
        return None
    return 1.0 / mean_log


def _pickands_alpha(sorted_desc: np.ndarray, k: int) -> float | None:
    if k < 2 or len(sorted_desc) <= 4 * k:
        return None
    xk = sorted_desc[k - 1]
    x2k = sorted_desc[2 * k - 1]
    x4k = sorted_desc[4 * k - 1]
    num = xk - x2k
    den = x2k - x4k
    if num <= 0 or den <= 0:
        return None
    gamma = float(np.log(num / den) / np.log(2.0))
    if gamma <= 0:
        return None
    return 1.0 / gamma


def _auto_k(values: np.ndarray) -> tuple[int | None, float]:
    n = len(values)
    if n < 120:
        return None, 0.0

    k_min = max(30, int(np.ceil(0.01 * n)))
    k_max = min(int(np.floor(0.2 * n)), 5000)
    if k_max <= k_min:
        return None, 0.0

    alphas: list[tuple[int, float]] = []
    for k in range(k_min, k_max + 1):
        a = _hill_alpha(values, k)
        if a is not None and np.isfinite(a):
            alphas.append((k, a))

    if len(alphas) < 20:
        return None, 0.0

    ks = np.array([k for k, _ in alphas], dtype=int)
    av = np.array([a for _, a in alphas], dtype=float)

    window = 15
    if len(av) <= window:
        return int(ks[len(ks) // 2]), 0.4

    rolling_var = np.array([np.var(av[i : i + window]) for i in range(len(av) - window)])
    idx = int(np.argmin(rolling_var))
    k_sel = int(ks[idx + window // 2])
    stability = float(1.0 / (1.0 + rolling_var[idx]))
    return k_sel, float(np.clip(stability, 0.0, 1.0))


def _scan_side(values: np.ndarray) -> tuple[float | None, float | None, int | None, float]:
    finite = values[np.isfinite(values)]
    if len(finite) < 10:
        return None, None, None, 0.0
    sorted_desc = np.sort(np.abs(finite))[::-1]
    k_sel, stability = _auto_k(sorted_desc)
    if not k_sel:
        return None, None, None, stability
    hill = _hill_alpha(sorted_desc, k_sel)
    pickands = _pickands_alpha(sorted_desc, max(2, k_sel // 4))
    return hill, pickands, k_sel, stability


def scan_tails(df: pd.DataFrame, threshold: float = 2.0) -> dict[str, TailColumnResult]:
    out: dict[str, TailColumnResult] = {}

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        vals = df[col].dropna().to_numpy(dtype=float)

        hill_r, pick_r, k_sel, stability = _scan_side(vals)
        hill_l, pick_l, _, _ = _scan_side(-vals)

        right = np.nanmedian([x for x in [hill_r, pick_r] if x is not None]) if any(x is not None for x in [hill_r, pick_r]) else None
        left = np.nanmedian([x for x in [hill_l, pick_l] if x is not None]) if any(x is not None for x in [hill_l, pick_l]) else None

        alpha_h = hill_r
        alpha_p = pick_r
        agree = None
        if alpha_h and alpha_p and alpha_h != 0:
            agree = abs(alpha_h - alpha_p) / abs(alpha_h)

        alpha_min = min([x for x in [right, left] if x is not None], default=None)
        infinite = bool(alpha_min is not None and alpha_min < threshold)

        out[col] = TailColumnResult(
            variable=col,
            alpha_hat_hill=alpha_h,
            alpha_hat_pickands=alpha_p,
            alpha_right=float(right) if right is not None else None,
            alpha_left=float(left) if left is not None else None,
            k_selected=k_sel,
            stability_score=stability,
            agreement_diagnostic=float(agree) if agree is not None else None,
            infinite_variance_candidate=infinite,
        )

    return out
