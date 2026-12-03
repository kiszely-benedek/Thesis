"""The data of the P2LH report: what `report.json` holds, defined once (design section 4)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0001.report_models import ArmCell, PairedDelta, SizePoint, Trend

SelfCheckVerdict = Literal["PASS", "FAIL", "NOT_RUN"]


class DeadlineRow(BaseModel):
    """One arm on one rung: the questions that ran past a time limit or were not answered."""

    model_config = ConfigDict(frozen=True)

    corpus_id: str
    arm: str
    n: int
    slow_120_ids: list[str]  # latency over 120 s: counted wrong in acc@120
    slow_300_ids: list[str]  # latency over 300 s: the per-question deadline of ContextRAG
    not_answered: dict[str, str]  # question id -> outcome, for every outcome but ANSWERED


class SelfCheck(BaseModel):
    """The registered X1 slope, recomputed over the three P2L rungs; it must match to 4 decimals."""

    model_config = ConfigDict(frozen=True)

    expected_slope: float
    expected_ci_low: float
    expected_ci_high: float
    found: Trend | None
    verdict: SelfCheckVerdict


class P2LHReport(BaseModel):
    """Every number of the P2LH report: arms, full graph against agent and cascade, the trends."""

    model_config = ConfigDict(frozen=True)

    cutoff_s: float
    n_boot: int
    seed: int
    rungs: list[str]
    sizes: list[SizePoint]
    scope_families: dict[str, list[str]]
    cells: list[ArmCell]
    agent_deltas: list[PairedDelta]  # full graph (ctx-high) minus agent
    agent_trend: Trend | None
    cascade_deltas: list[PairedDelta]  # full graph minus cascade
    cascade_trend: Trend | None
    self_check: SelfCheck
    deadlines: list[DeadlineRow]
    absent: list[str]
