from __future__ import annotations

import argparse
import json
from typing import Any

from tabulate import tabulate

from usde.services.workflow import run_workflow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="USDE CLI")
    parser.add_argument("--source-type", required=True, choices=["csv", "parquet", "sql", "api"], help="Input source type")
    parser.add_argument("--source", help="Path to CSV/Parquet/SQLite file")
    parser.add_argument("--query", help="SQL query (required for --source-type sql)")
    parser.add_argument("--records-json", help="JSON array string for api records ingestion")
    parser.add_argument("--columns", nargs="*", default=None, help="Optional selected columns")
    parser.add_argument("--json", action="store_true", help="Print full JSON envelope")
    return parser


def _parse_records(raw: str | None) -> list[dict[str, Any]] | None:
    if not raw:
        return None
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("records-json must be a JSON array")
    return data


def main() -> None:
    args = build_parser().parse_args()
    records = _parse_records(args.records_json)

    out = run_workflow(
        source_type=args.source_type,
        source=args.source,
        columns=args.columns,
        records=records,
        query=args.query,
    )

    for t in out.tables:
        print(f"\n## {t['name']}\n")
        print(tabulate(t["rows"], headers=t["headers"], tablefmt="github", floatfmt=".4f"))

    if args.json:
        print("\n## OutputEnvelope JSON\n")
        print(json.dumps(out.model_dump(), indent=2))


if __name__ == "__main__":
    main()
