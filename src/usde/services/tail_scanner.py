from __future__ import annotations

import numpy as np
import pandas as pd


def _hill_estimator(values: np.ndarray, k: int) -> float | None:
    x = np.sort(np.abs(values[np.isfinite(values)]))
    if len(x) <= k or k < 3:
        return None
    top = x[-k:]
    x_k = x[-k - 1]
    if x_k <= 0:
        return None
    mean_log = float(np.mean(np.log(top / x_k)))
    if not np.isfinite(mean_log) or mean_log <= 0:
        return None
    return 1.0 / mean_log


def _pickands_estimator(values: np.ndarray, k: int) -> float | None:
    x = np.sort(np.abs(values[np.isfinite(values)]))
    if len(x) < 4 * k or k < 2:
        return None
    xk = x[-k]
    x2k = x[-2 * k]
    x4k = x[-4 * k]
    denom = (x2k - x4k)
    numer = (xk - x2k)
    if denom <= 0 or numer <= 0:
        return None
    return float(np.log(numer / denom) / np.log(2))


def scan_tail(df: pd.DataFrame, k: int = 25, threshold: float = 2.0) -> dict[str, dict[str, float | bool | None]]:
    out: dict[str, dict[str, float | bool | None]] = {}

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        vals = df[col].dropna().to_numpy(dtype=float)
        hill = _hill_estimator(vals, k)
        pickands = _pickands_estimator(vals, max(2, min(k // 2, 20)))

        alpha_candidates = [x for x in [hill, pickands] if x is not None and np.isfinite(x)]
        alpha = float(np.median(alpha_candidates)) if alpha_candidates else None
        out[col] = {
            "hill_alpha": hill,
            "pickands_alpha": pickands,
            "alpha_estimate": alpha,
            "infinite_variance_flag": bool(alpha is not None and alpha < threshold),
        }
    return out
