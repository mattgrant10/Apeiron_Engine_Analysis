.PHONY: api test

api:
	bash infra/scripts/run_api.sh

test:
	PYTHONPATH="apps/api/src:packages/core/src:packages/ingest/src:packages/normalizer/src:packages/tail/src:packages/dependence/src:packages/simulation/src:packages/orchestration/src:src" pytest -q
