from __future__ import annotations

from usdems_core.contracts import PipelineStage


VALID_TRANSITIONS = {
    PipelineStage.INGEST: {PipelineStage.NORMALIZE, PipelineStage.ERROR},
    PipelineStage.NORMALIZE: {PipelineStage.STATIONARITY, PipelineStage.ERROR},
    PipelineStage.STATIONARITY: {PipelineStage.TAIL_SCAN, PipelineStage.ERROR},
    PipelineStage.TAIL_SCAN: {PipelineStage.DEPENDENCE, PipelineStage.ERROR},
    PipelineStage.DEPENDENCE: {PipelineStage.COMPLETE, PipelineStage.SIMULATE, PipelineStage.ERROR},
    PipelineStage.SIMULATE: {PipelineStage.COMPLETE, PipelineStage.ERROR},
    PipelineStage.COMPLETE: set(),
    PipelineStage.ERROR: set(),
}


def assert_transition(current: PipelineStage, nxt: PipelineStage) -> None:
    if nxt not in VALID_TRANSITIONS[current]:
        raise ValueError(f"invalid pipeline transition: {current} -> {nxt}")
