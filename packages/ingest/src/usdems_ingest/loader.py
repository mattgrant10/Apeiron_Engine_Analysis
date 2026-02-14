from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def load_from_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(Path(path))


def load_from_parquet(path: str) -> pd.DataFrame:
    return pd.read_parquet(Path(path))


def load_from_sqlite(sqlite_path: str, query: str) -> pd.DataFrame:
    conn = sqlite3.connect(sqlite_path)
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


def load_from_api_records(records: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame.from_records(records)
