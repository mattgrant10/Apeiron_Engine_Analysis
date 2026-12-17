# Apeiron | Distribution and tail diagnostics

The [Python implementation](src/usde/) fits distributional diagnostics and runs simulations. The [API contract](docs/API_CONTRACT.md) describes how the service exposes those computations. The separate web application directories are design scaffolding.

To trace a complete example, read the [workflow test](tests/test_workflow.py), then the [API tests](tests/test_api.py). In a configured environment run `PYTHONPATH=src python -m pytest tests`.

## Repository Structure

```text
.
├── apps/
│   ├── api/
│   │   └── src/
│   └── web/
├── packages/
│   ├── core/
│   ├── ingest/
│   ├── normalizer/
│   ├── tail/
│   ├── dependence/
│   ├── simulation/
│   └── orchestration/
├── config/
│   └── default.yaml
├── docs/
│   ├── IMPLEMENTATION_PLAN.md
│   ├── IMPLEMENTATION_MAP.md
│   ├── API_CONTRACT.md
│   ├── CHARTSPEC.md
│   └── TECHNICAL_BLUEPRINT_SUMMARY.md
├── infra/
│   └── scripts/run_api.sh
├── src/usde/                        # backward-compatible baseline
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
├── Makefile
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

2. Start monorepo API:
```bash
make api
```

3. Run legacy CLI analysis (full tables + progress bars):
```bash
usde-cli --source-type csv --source path/to/data.csv --columns x y z
```

4. Run tests:
```bash
make test
```

## Current Capabilities

1. Canonical contracts in `packages/core`:
   - `NormalizedDataset`
   - `AnalysisState`
   - `OutputEnvelope`
   - `ProgressEvent`
2. Multi-source ingestion and normalization with deterministic fingerprinting.
3. Tail scanning (Hill/Pickands), left/right alpha scan, and infinite-variance gating.
4. Dependence mapping with pseudo-observations and empirical tail dependence matrices.
5. Chunked simulation engine with backend abstraction (`cpu`, optional `torch-mps`) and preview/full workflows.
6. FastAPI endpoint surface aligned to the implementation map:
   - dataset ingestion/profile routes
   - analysis run/result/table/drilldown routes
   - simulation preview/full routes
   - WebSocket progress stream.

## Extending

1. Replace empirical dependence mapper with full copula fit pipeline in `packages/dependence`.
2. Extend `packages/simulation` with JAX Metal backend and richer SDE families.
3. Implement full React app in `apps/web` against `docs/API_CONTRACT.md` and `docs/CHARTSPEC.md`.
4. Add artifact persistence (Redis/object storage) behind `packages/orchestration`.
