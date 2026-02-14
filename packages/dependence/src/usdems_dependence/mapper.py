from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(slots=True)
class DependenceResult:
    kendall_tau_matrix: dict[str, dict[str, float]]
    spearman_rho_matrix: dict[str, dict[str, float]]
    pearson_corr_matrix: dict[str, dict[str, float]]
    lambda_u_matrix: dict[str, dict[str, float]]
    lambda_l_matrix: dict[str, dict[str, float]]
    contagion_flag_mask: dict[str, dict[str, bool]]


def pseudo_observations(df: pd.DataFrame) -> pd.DataFrame:
    num = df.select_dtypes(include=["number"]).dropna()
    n = len(num)
    if n == 0:
        return pd.DataFrame()
    ranks = num.rank(method="average")
    return ranks / (n + 1.0)


def _empirical_tail_dependence(u: pd.Series, v: pd.Series, q: float = 0.95) -> tuple[float, float]:
    upper_u = u >= q
    upper_v = v >= q
    lower_u = u <= (1.0 - q)
    lower_v = v <= (1.0 - q)

    den_u = max(float(upper_u.mean()), 1e-12)
    den_l = max(float(lower_u.mean()), 1e-12)
    lambda_u = float((upper_u & upper_v).mean() / den_u)
    lambda_l = float((lower_u & lower_v).mean() / den_l)
    return lambda_u, lambda_l


def map_dependence(df: pd.DataFrame, tail_threshold: float = 0.2, excess_threshold: float = 0.1) -> DependenceResult:
    u = pseudo_observations(df)
    if u.empty:
        empty: dict[str, dict[str, float]] = {}
        flags: dict[str, dict[str, bool]] = {}
        return DependenceResult(empty, empty, empty, empty, empty, flags)

    kendall = u.corr(method="kendall")
    spearman = u.corr(method="spearman")
    pearson = u.corr(method="pearson")

    cols = u.columns.tolist()
    lambda_u_m = pd.DataFrame(np.eye(len(cols)), index=cols, columns=cols, dtype=float)
    lambda_l_m = pd.DataFrame(np.eye(len(cols)), index=cols, columns=cols, dtype=float)
    flags = pd.DataFrame(False, index=cols, columns=cols)

    for i, a in enumerate(cols):
        for j, b in enumerate(cols):
            if j < i:
                continue
            if i == j:
                continue
            lu, ll = _empirical_tail_dependence(u[a], u[b])
            lambda_u_m.loc[a, b] = lu
            lambda_u_m.loc[b, a] = lu
            lambda_l_m.loc[a, b] = ll
            lambda_l_m.loc[b, a] = ll

            tail_strength = max(lu, ll)
            linear_strength = abs(float(pearson.loc[a, b]))
            excess_tail = tail_strength - linear_strength
            flag = bool(tail_strength > tail_threshold or excess_tail > excess_threshold)
            flags.loc[a, b] = flag
            flags.loc[b, a] = flag

    return DependenceResult(
        kendall_tau_matrix=kendall.to_dict(),
        spearman_rho_matrix=spearman.to_dict(),
        pearson_corr_matrix=pearson.to_dict(),
        lambda_u_matrix=lambda_u_m.to_dict(),
        lambda_l_matrix=lambda_l_m.to_dict(),
        contagion_flag_mask=flags.to_dict(),
    )
