from __future__ import annotations

import numpy as np
import pandas as pd


def map_dependencies(df: pd.DataFrame) -> dict[str, object]:
    num = df.select_dtypes(include=["number"]).dropna()
    if num.empty:
        return {"rank_corr": {}, "tail_dependence": {}}

    rank_corr = num.corr(method="spearman").to_dict()

    td: dict[str, dict[str, float]] = {}
    cols = num.columns.tolist()
    q_hi = num.quantile(0.95)
    q_lo = num.quantile(0.05)

    for i, a in enumerate(cols):
        td[a] = {}
        for j, b in enumerate(cols):
            if i == j:
                td[a][b] = 1.0
                continue
            hi_joint = ((num[a] >= q_hi[a]) & (num[b] >= q_hi[b])).mean()
            lo_joint = ((num[a] <= q_lo[a]) & (num[b] <= q_lo[b])).mean()
            td[a][b] = float(max(hi_joint, lo_joint))

    return {"rank_corr": rank_corr, "tail_dependence": td}
