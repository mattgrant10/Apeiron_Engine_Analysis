from __future__ import annotations

import argparse
import json

from tabulate import tabulate

from usde.services.workflow import run_csv_workflow


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="USDE CLI")
    parser.add_argument("--csv", required=True, help="Path to CSV file")
    parser.add_argument("--columns", nargs="*", default=None, help="Optional selected columns")
    parser.add_argument("--json", action="store_true", help="Print full JSON envelope")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    out = run_csv_workflow(args.csv, args.columns)

    for t in out.tables:
        print(f"\n## {t['name']}\n")
        print(tabulate(t["rows"], headers=t["headers"], tablefmt="github", floatfmt=".4f"))

    kpi_rows = [[k, v] for k, v in out.kpis.items()]
    print("\n## KPIs\n")
    print(tabulate(kpi_rows, headers=["metric", "value"], tablefmt="github"))

    if args.json:
        print("\n## OutputEnvelope JSON\n")
        print(json.dumps(out.model_dump(), indent=2))


if __name__ == "__main__":
    main()
