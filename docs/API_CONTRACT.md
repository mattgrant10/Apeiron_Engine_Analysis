# API Contract (v0.2)

## Health
- `GET /health`

## Datasets
- `POST /datasets/upload`
  - body: `{ "path": str, "source_type": "csv"|"parquet", "dataset_id"?: str }`
- `POST /datasets/ingest/sql`
  - body: `{ "sqlite_path": str, "query": str, "dataset_id"?: str }`
- `POST /datasets/ingest/api`
  - body: `{ "records": [object], "dataset_id"?: str }`
- `GET /datasets`
- `GET /datasets/{dataset_id}/profile`

## Analysis
- `POST /analysis/run`
  - body: `{ dataset_id, selected_variables?, preprocess_config?, tail_settings?, dependency_settings?, simulation_params? }`
  - returns: `{ run_id, cache_hash }`
- `GET /analysis/{run_id}/results`
  - returns: `OutputEnvelope`
- `GET /analysis/{run_id}/tables/{table_id}?offset=0&limit=200`
- `POST /analysis/{run_id}/drilldown`
  - body: `{ variable, quantile=0.99, side="right"|"left" }`

## Simulation
- `POST /simulation/{run_id}/preview/init`
- `POST /simulation/{run_id}/preview/update`
  - body: `{ mu, sigma }`
- `POST /simulation/{run_id}/full/run`
- `GET /simulation/{run_id}/full/results`

## WebSocket
- `WS /ws/progress/{run_id}`
  - emits `ProgressEvent` stream.
