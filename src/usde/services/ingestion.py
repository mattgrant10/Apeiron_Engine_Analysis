from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def load_csv(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(Path(path))


def load_parquet(path: str | Path) -> pd.DataFrame:
    return pd.read_parquet(Path(path))


def load_sqlite(query: str, sqlite_path: str | Path) -> pd.DataFrame:
    conn = sqlite3.connect(str(sqlite_path))
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


def load_api_records(records: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame.from_records(records)
