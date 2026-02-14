from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import boxcox
from statsmodels.tsa.stattools import adfuller, kpss

from usdems_core.contracts import (
    FeatureType,
    MissingnessProfile,
    NormalizedDataset,
    StorageRef,
    TimeIndexMeta,
    TransformRecord,
)
from usdems_ingest.fingerprint import fingerprint_dataframe


@dataclass(slots=True)
class NormalizerOutput:
    normalized_df: pd.DataFrame
    stationarity: dict[str, dict[str, float | str | None]]
    normalized_dataset: NormalizedDataset


def infer_feature_type(series: pd.Series) -> FeatureType:
    if pd.api.types.is_datetime64_any_dtype(series):
        return FeatureType.DATETIME
    if pd.api.types.is_numeric_dtype(series):
        clean = series.dropna()
        if len(clean) and (clean % 1 == 0).all() and (clean >= 0).all():
            return FeatureType.COUNT
        return FeatureType.CONTINUOUS
    return FeatureType.CATEGORICAL


def stationarity_gate(series: pd.Series, alpha_sig: float = 0.05) -> dict[str, float | str | None]:
    clean = series.dropna()
    if len(clean) < 40:
        return {"adf_pvalue": None, "kpss_pvalue": None, "stationarity_class": "undetermined"}

    adf_p = None
    kpss_p = None
    try:
        adf_p = float(adfuller(clean, autolag="AIC")[1])
    except Exception:
        pass
    try:
        kpss_p = float(kpss(clean, regression="c", nlags="auto")[1])
    except Exception:
        pass

    if adf_p is not None and adf_p < alpha_sig and kpss_p is not None and kpss_p > alpha_sig:
        klass = "stationary"
    elif adf_p is not None and adf_p > alpha_sig and kpss_p is not None and kpss_p < alpha_sig:
        klass = "non_stationary"
    elif adf_p is not None and adf_p < alpha_sig and kpss_p is not None and kpss_p < alpha_sig:
        klass = "trend_stationary"
    else:
        klass = "undetermined"

    return {"adf_pvalue": adf_p, "kpss_pvalue": kpss_p, "stationarity_class": klass}


def robust_scale_median_mad(df: pd.DataFrame, epsilon: float = 1e-8) -> tuple[pd.DataFrame, list[TransformRecord], list[str]]:
    scaled = df.copy()
    history: list[TransformRecord] = []
    flags: list[str] = []

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        med = float(df[col].median())
        mad = float(np.median(np.abs(df[col].dropna() - med)))
        if mad < epsilon:
            flags.append(f"near_constant:{col}")
        denom = mad + epsilon
        sigma_eq = 1.4826 * mad
        scaled[col] = (df[col] - med) / denom
        history.append(
            TransformRecord(
                name="median_mad_scale",
                column=col,
                params={"median": med, "mad": mad, "epsilon": epsilon, "sigma_equivalent": sigma_eq},
                reason="robust_initial_scaling",
                reversible=True,
            )
        )

    return scaled, history, flags


def apply_transform_policy(df: pd.DataFrame, feature_types: dict[str, FeatureType]) -> tuple[pd.DataFrame, list[TransformRecord]]:
    out = df.copy()
    history: list[TransformRecord] = []

    for col, ftype in feature_types.items():
        if col not in out.columns:
            continue

        if ftype == FeatureType.COUNT:
            vals = out[col]
            min_v = float(vals.min()) if len(vals.dropna()) else 0.0
            if min_v <= 0:
                offset = abs(min_v) + 1.0
                vals = vals + offset
            else:
                offset = 0.0
            try:
                transformed, lam = boxcox(vals.ffill().bfill() + 1e-8)
                out[col] = transformed
                history.append(
                    TransformRecord(
                        name="boxcox",
                        column=col,
                        params={"lambda": float(lam), "offset": offset},
                        reason="count_stabilization",
                        reversible=False,
                    )
                )
            except Exception:
                pass

        elif ftype == FeatureType.CONTINUOUS:
            vals = out[col]
            if (vals > 0).all() and len(vals) > 1:
                out[col] = np.log(vals).diff().fillna(0.0)
                history.append(
                    TransformRecord(
                        name="log_returns",
                        column=col,
                        params={},
                        reason="positive_continuous_series",
                        reversible=False,
                    )
                )
            elif len(vals) > 1:
                out[col] = vals.diff().fillna(0.0)
                history.append(
                    TransformRecord(
                        name="differencing",
                        column=col,
                        params={"lag": 1},
                        reason="non_positive_continuous_series",
                        reversible=False,
                    )
                )

    return out, history


def _detect_time_index_meta(df: pd.DataFrame, feature_types: dict[str, FeatureType]) -> TimeIndexMeta | None:
    dt_cols = [c for c, ft in feature_types.items() if ft == FeatureType.DATETIME]
    if not dt_cols:
        return None
    col = dt_cols[0]
    parsed = pd.to_datetime(df[col], errors="coerce")
    return TimeIndexMeta(column=col, is_monotonic=bool(parsed.is_monotonic_increasing))


def normalize_dataframe(df: pd.DataFrame, dataset_id: str, source_type: str) -> NormalizerOutput:
    feature_types = {c: infer_feature_type(df[c]) for c in df.columns}
    stationarity = {
        c: stationarity_gate(df[c])
        for c, t in feature_types.items()
        if t in {FeatureType.CONTINUOUS, FeatureType.COUNT}
    }

    transformed, transform_history = apply_transform_policy(df, feature_types)
    scaled_df, scale_history, quality_flags = robust_scale_median_mad(transformed)

    missing_col = {c: float(df[c].isna().mean()) for c in df.columns}
    missing_profile = MissingnessProfile(per_column_rate=missing_col, overall_rate=float(df.isna().mean().mean()))

    normalized = NormalizedDataset(
        dataset_id=dataset_id,
        dataset_fingerprint=fingerprint_dataframe(df),
        source_type=source_type,  # type: ignore[arg-type]
        schema_map={c: c for c in df.columns},
        feature_types=feature_types,
        time_index_meta=_detect_time_index_meta(df, feature_types),
        missingness_profile=missing_profile,
        quality_flags=quality_flags,
        transform_history=transform_history + scale_history,
        storage_ref=StorageRef(kind="memory", locator=f"memory://{dataset_id}"),
    )

    return NormalizerOutput(normalized_df=scaled_df, stationarity=stationarity, normalized_dataset=normalized)
