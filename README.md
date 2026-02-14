# Universal Stochastic Data Explorer & Modeling Suite

Production-ready starter repository implementing a modular baseline for:
- normalized arbitrary data ingestion,
- stochastic/tail/dependency analytics,
- conversational-ready analysis orchestration,
- terminal table outputs via `tabulate`,
- progress feedback via `tqdm`,
- FastAPI service interface for dashboard integration.

## Repository Structure

```text
.
├── config/
│   └── default.yaml
├── docs/
│   ├── IMPLEMENTATION_PLAN.md
│   └── TECHNICAL_BLUEPRINT_SUMMARY.md
├── scripts/
│   └── run_server.sh
├── src/usde/
│   ├── api/
│   │   ├── app.py
│   │   └── routes/
│   │       ├── analysis.py
│   │       └── health.py
│   ├── core/
│   │   ├── config.py
│   │   └── state.py
│   ├── models/
│   │   ├── contracts.py
│   │   └── events.py
│   ├── services/
│   │   ├── dependency_mapper.py
│   │   ├── normalizer.py
│   │   ├── simulator.py
│   │   ├── tail_scanner.py
│   │   └── workflow.py
│   ├── utils/
│   │   └── cache.py
│   └── cli.py
├── tests/
│   ├── test_contracts.py
│   └── test_workflow.py
├── pyproject.toml
└── .gitignore
```

## Quick Start

1. Create env and install:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

2. Start API:
```bash
bash scripts/run_server.sh
```

3. Run CLI analysis (full tables + progress bars):
```bash
usde-cli --source-type csv --source path/to/data.csv --columns x y z
```

4. Run tests:
```bash
pytest -q
```

## Current Capabilities

- Ingest CSV, Parquet, SQLite SQL query output, and API JSON records.
- Apply robust scaling (Median/MAD) with transformation metadata.
- Stationarity gate with ADF/KPSS (when sufficient data).
- Tail scanning with Hill/Pickands estimates and Gaussian gate (`alpha < 2`).
- Dependency matrix and tail dependence approximations (`lambda_u`,`lambda_l`).
- Chunked Monte Carlo simulation with progress bars.
- Result packaging into `OutputEnvelope` with classification labels and recommendations.
- API endpoint `POST /analysis/run` for unified workflow execution.
- WebSocket endpoint `/analysis/progress` for stage progress events.

## Extending

- Add additional source connectors under `services/ingestion.py`.
- Upgrade copula fitting in `services/dependency_mapper.py`.
- Add MPS-specific GPU backends in `services/simulator.py`.
- Extend route set in `api/routes/analysis.py`.
