from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

from usde.models.contracts import NormalizedDataset


def _detect_feature_type(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        if (series.dropna() % 1 == 0).all():
            return "count"
        return "continuous"
    return "categorical"


def _stationarity_tests(series: pd.Series) -> dict[str, Any]:
    clean = series.dropna()
    if len(clean) < 40:
        return {"adf_pvalue": None, "kpss_pvalue": None, "stationarity_class": "undetermined"}

    out: dict[str, Any] = {"adf_pvalue": None, "kpss_pvalue": None, "stationarity_class": "undetermined"}

    try:
        out["adf_pvalue"] = float(adfuller(clean, autolag="AIC")[1])
    except Exception:
        pass

    try:
        out["kpss_pvalue"] = float(kpss(clean, regression="c", nlags="auto")[1])
    except Exception:
        pass

    adf_ok = out["adf_pvalue"] is not None and out["adf_pvalue"] < 0.05
    kpss_ok = out["kpss_pvalue"] is not None and out["kpss_pvalue"] > 0.05
    if adf_ok and kpss_ok:
        out["stationarity_class"] = "stationary"
    elif not adf_ok and not kpss_ok:
        out["stationarity_class"] = "non_stationary"
    else:
        out["stationarity_class"] = "trend_stationary"
    return out


def _median_mad_scale(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    scaled = df.copy()
    history: list[dict[str, Any]] = []

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        med = float(df[col].median())
        mad = float(np.median(np.abs(df[col].dropna() - med)))
        mad = mad if mad > 0 else 1.0
        scaled[col] = (df[col] - med) / mad
        history.append({"type": "median_mad_scale", "column": col, "median": med, "mad": mad})

    return scaled, history


def normalize_csv(path: str | Path, dataset_id: str | None = None) -> tuple[NormalizedDataset, pd.DataFrame, dict[str, Any]]:
    p = Path(path)
    df = pd.read_csv(p)

    feature_types = {c: _detect_feature_type(df[c]) for c in df.columns}
    missingness = {c: float(df[c].isna().mean()) for c in df.columns}
    schema_map = {c: c for c in df.columns}

    scaled_df, history = _median_mad_scale(df)

    stationarity: dict[str, Any] = {}
    for col, ftype in feature_types.items():
        if ftype in {"continuous", "count"}:
            stationarity[col] = _stationarity_tests(df[col])

    nd = NormalizedDataset(
        dataset_id=dataset_id or p.stem,
        source_type="csv",
        schema_map=schema_map,
        feature_types=feature_types,
        missingness_profile=missingness,
        transform_history=history,
        quality_flags=[],
        rows=scaled_df.head(20).to_dict(orient="records"),
    )

    return nd, scaled_df, stationarity
