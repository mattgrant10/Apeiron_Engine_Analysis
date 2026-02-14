#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="apps/api/src:packages/core/src:packages/ingest/src:packages/normalizer/src:packages/tail/src:packages/dependence/src:packages/simulation/src:packages/orchestration/src:src:${PYTHONPATH:-}"
uvicorn main:app --app-dir apps/api/src --host 0.0.0.0 --port 8001 --reload
