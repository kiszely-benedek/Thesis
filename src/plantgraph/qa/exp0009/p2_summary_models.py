"""The data shapes of `reports/p2/summary.json` (design §9): every number the summary prints."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

DEFERRED_LADDER_LINE = "X1/X2: not run in this stage (deferred to P2L)"
BANNER = (
    "Resolutions of the identity arm (ADR-0071). R5: ask the 235 scope-R questions of each "
    "plant, score the 180-question headline scope. R6: the resolver thresholds are EXP-0008's, "
    "unchanged. R7: the deciders run on the five 1,000-sheet V corpora; their scores are "
    "descriptive and I1-I4 are not re-judged. R8: EXP-0008's E1-E4 rules are applied verbatim."
)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class ArmLine(_Frozen):
    """One arm's accuracy at the cutoff with its interval, and its new spend."""

    label: str
    n: int
    n_correct: int
    accuracy: float
    ci_low: float
    ci_high: float
    spend_usd: float


class ClaimLine(_Frozen):
    """One claim of E1-E4: the difference, its interval, the rule and the verdict."""

    claim: str
    description: str
    difference: float
    ci_low: float
    ci_high: float
    rule: str
    passed: bool


class GroupLine(_Frozen):
    """Correct answers of one arm among the exposed or the unexposed questions."""

    group: str
    arm: str
    n: int
    n_correct: int


class DeciderLine(_Frozen):
    """One decider on one V corpus: pair-level precision, recall and F1."""

    v_id: str
    decider: str
    precision: float | None
    recall: float | None
    f1: float | None


class CorpusLine(_Frozen):
    """One V corpus: its candidate pairs and the blocking completeness I0 (a gate)."""

    v_id: str
    n_candidates: int
    i0: float | None


class D4Line(_Frozen):
    """What D4 (the model decider) cost on one V corpus and how it behaved."""

    v_id: str
    n_calls: int
    cost_usd: float
    parse_failure_rate: float | None
    latency_p50_s: float | None
    latency_p95_s: float | None


class VersionLine(_Frozen):
    """One arm's accuracy on the v2.1 plants (EXP-0008) and the v2.2 plants (P2), unpaired."""

    label: str
    v21: float
    v22: float
    difference: float


class SpendLine(_Frozen):
    """One step's spend against its ceiling."""

    step: str
    spent_usd: float
    ceiling_usd: float


class RaiseLine(_Frozen):
    """One ceiling raise."""

    step: str
    to_usd: float
    reason: str
    at: str


class StageTime(_Frozen):
    """Machine time of one stage, from `run_p2.log`."""

    stage: str
    hours: float


class P2Summary(_Frozen):
    """Everything `summary.md` prints, as numbers."""

    banner: str
    ladder_line: str
    n_questions: int
    n_plants: int
    arms: list[ArmLine]
    claims: list[ClaimLine]
    groups: list[GroupLine]
    corpora: list[CorpusLine]
    deciders: list[DeciderLine]
    d4: list[D4Line]
    versions: list[VersionLine]
    steps: list[SpendLine]
    ledger_spent_usd: float
    ledger_cap_usd: float
    whole_root_ledger_line: str
    raises: list[RaiseLine]
    stage_times: list[StageTime]
