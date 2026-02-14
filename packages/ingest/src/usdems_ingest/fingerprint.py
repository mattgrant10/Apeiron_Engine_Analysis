from __future__ import annotations

import hashlib

import pandas as pd


def fingerprint_dataframe(df: pd.DataFrame) -> str:
    normalized = df.copy()
    normalized = normalized.sort_index(axis=1)
    row_hash = pd.util.hash_pandas_object(normalized, index=True).to_numpy()
    digest = hashlib.sha256(row_hash.tobytes()).hexdigest()
    return digest
