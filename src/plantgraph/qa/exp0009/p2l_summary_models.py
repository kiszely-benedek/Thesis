"""The data shapes of `reports/p2l/summary.json`: every number the P2L summary prints."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

BANNER = (
    "Resolutions of the ladder (ADR-0072). R1: H1g22 is the first plant whose one-unit plan has "
    "one process sheet, so the smallest rung has 2 sheets (process plus utility network). R2: "
    "H3, H10 and H30 take the fewest units whose total reaches the target. R3: every document is "
    "untagged. R4: scope R, the five unavailable families dropped. R9: ContextRAG runs on the "
    "first three rungs only, so X1's slope has three points. R10: X1-X5 use the ladder report's "
    "bootstrap (10000 resamples, seed 20261101), one plant per rung. R11: X5's big corpora are "
    "the first sealed plant of each scale. R12: no scorer audit of the P2L rows. R13: the ids "
    "H1g22 to H30g22 name the nominal rung, so every table prints the realized sheets; the "
    "v2.1 against v2.2 comparison is unpaired and descriptive."
)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class RungLine(_Frozen):
    """One ladder rung: its size, accuracy per arm (common scope), cost and latency ratios."""

    corpus_id: str
    sheets: int
    n_all: int
    n_common: int
    acc_contextrag: float | None  # None where the arm has no run (ContextRAG at 30 sheets)
    acc_cascade: float | None
    acc_agent: float | None
    acc_cypher: float | None
    cost_contextrag_usd: float | None  # mean $ per question, all-families scope
    cost_cascade_usd: float | None
    cost_ratio: float | None  # ContextRAG over cascade
    latency_ratio: float | None  # median latency, ContextRAG over cascade
    prompt_chars: int | None
    prompt_tokens: int | None  # median over the ContextRAG calls


class ClaimLine(_Frozen):
    """One claim of X1-X6, its verdict and its value text (rung ids followed by their sheets)."""

    id: str
    verdict: str
    value: str


class VersionRung(_Frozen):
    """The same rung on v2.1 (EXP-0008) and v2.2 plants, side by side."""

    corpus_id_v21: str
    sheets_v21: int
    corpus_id_v22: str
    sheets_v22: int
    acc_contextrag_v21: float | None
    acc_contextrag_v22: float | None
    acc_cascade_v21: float | None
    acc_cascade_v22: float | None


class VersionClaim(_Frozen):
    """One claim's verdict on v2.1 and v2.2."""

    id: str
    verdict_v21: str
    verdict_v22: str


class RunSpend(_Frozen):
    """What one run folder paid."""

    run: str
    spent_usd: float


class StageTime(_Frozen):
    """Machine hours one stage took, from the `run_p2l.log` START and DONE lines."""

    stage: str
    hours: float


class P2LSummary(_Frozen):
    """Everything `summary.md` prints."""

    banner: str
    rungs: list[RungLine]
    claims: list[ClaimLine]
    versions: list[VersionRung]
    version_claims: list[VersionClaim]
    planned_usd: float | None  # the design's estimate; None when `estimate.json` is absent
    reestimated_usd: float | None
    runs: list[RunSpend]
    p2l_spent_usd: float
    p2l_cap_usd: float
    ledger_line: str  # the root runs and audit ledgers
    program_line: str
    stage_times: list[StageTime]
