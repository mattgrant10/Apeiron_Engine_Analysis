# USDEMS Implementation Map

## Purpose
This map translates the blueprint into executable architecture boundaries, contracts, and implementation sequence.

## Design Intent
Build a domain-agnostic risk analytics workbench that ingests arbitrary data, normalizes with robust stationarity-aware transforms, detects heavy tails with explicit gating, maps nonlinear dependence, and runs GPU-accelerated simulation with interactive API/WebSocket output.

## Monorepo Layout
```text
apps/api/
apps/web/
packages/core/
packages/ingest/
packages/normalizer/
packages/tail/
packages/dependence/
packages/simulation/
packages/orchestration/
infra/
docs/
```

## Layer Responsibilities
1. Ingest and schema: source loading + deterministic fingerprinting.
2. Smart normalizer: ADF/KPSS, transform policy, Median/MAD scaling.
3. Tail scanner: Hill/Pickands, left/right tail scan, alpha gating.
4. Dependence mapper: pseudo-observations, tail dependence and contagion flags.
5. Simulation: backend abstraction, chunking, preview/full modes.
6. Orchestration: stage DAG, cache hash with algorithm versions, output envelope.
7. Presentation: FastAPI REST + WebSocket progress stream.

## Hard Rules
1. Contracts in `packages/core` are canonical and versioned.
2. If alpha below 2, gaussian models are disabled and noise family switches away from gaussian.
3. Every transformation is recorded in `transform_history`.
4. Cache key includes algorithm versions to prevent stale reuse.
5. Tail dependence is primary dependence metric in UI payloads.

## Delivery Status
1. Canonical contracts implemented.
2. Pipeline orchestrator implemented.
3. REST and WebSocket endpoints implemented per map.
4. Simulation preview and full run APIs implemented.
5. Placeholder web scaffold created for UI team handoff.
