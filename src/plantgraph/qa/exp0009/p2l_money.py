"""Stage P2L's money: cost keys, the estimate, the $4.03 ledger, run caps and the ContextRAG guard.

Design `exp0009-p2l-ladder.md` section 8. A **cost key** is the dollars one question costs one arm
on one rung, measured on EXP-0008's v2.1 ladder and rescaled to v2.2's prompt sizes. A run's cap is
its questions x its key x 1.5. P2L has its own ledger (every call file under `p2l/`) and, because
the registered runs ledger is a frozen $26.87, every cap is also cut to what that ledger has left.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0001.prompt_size import PROMPT_FRAME_CHARS, PromptSize
from plantgraph.qa.exp0008.ledger import LedgerExhausted, paid_usd_of_calls
from plantgraph.qa.exp0009 import caps, ledger, p2_ledger
from plantgraph.qa.exp0009.p2l_plan import P2LPlan

P2L_LEDGER_CAP_USD = 4.03
P2L_FOLDER = "p2l"
#: v2.2 prompt size per sheet, measured on D100g22 (design section 8), plus the fixed prompt frame
CHARS_PER_SHEET = 38_325

#: dollars per question, keyed `<arm>-<corpus id>`: `cyp` = Cypher tier, `ag` = agent tier,
#: `ctx` = ContextRAG high (design section 8; ContextRAG is not run on H30g22, so it has no key)
COST_KEYS_USD: dict[str, float] = {
    "cyp-H1g22": 0.000517, "cyp-H3g22": 0.000561, "cyp-H10g22": 0.000599, "cyp-H30g22": 0.000651,
    "ag-H1g22": 0.000461, "ag-H3g22": 0.000627, "ag-H10g22": 0.001045, "ag-H30g22": 0.001495,
    "ctx-H1g22": 0.004588, "ctx-H3g22": 0.008574, "ctx-H10g22": 0.020097,
}  # fmt: skip
ARMS = ("cyp", "ag", "ctx")
CASCADE_ARMS = ("cyp", "ag")


class Estimate(BaseModel):
    """What the ladder is expected to cost, in dollars."""

    model_config = ConfigDict(frozen=True)

    cascade_usd: float  # both tiers, every rung
    contextrag_usd: float  # ContextRAG high, the rungs that run it

    @property
    def total_usd(self) -> float:
        """The cascade and ContextRAG together."""
        return round(self.cascade_usd + self.contextrag_usd, 4)


class EstimateRecord(BaseModel):
    """`p2l/estimate.json`: the plan's estimate and the re-estimate from the real inputs."""

    model_config = ConfigDict(frozen=True)

    question_counts: dict[str, int]  # per rung
    prompt_chars: dict[str, int]  # per ContextRAG rung, measured
    planned: Estimate  # the design's 58/66/74/76 questions at the predicted prompt sizes
    reestimated: Estimate
    own_caps_total_usd: float
    ledger_cap_usd: float = P2L_LEDGER_CAP_USD


PLANNED_COUNTS = {"H1g22": 58, "H3g22": 66, "H10g22": 74, "H30g22": 76}


def cost_key(arm: str, corpus_id: str) -> str:
    """`cyp-H3g22`, `ag-H10g22`, `ctx-H1g22`.

    Raises:
        ValueError: no such key (for example ContextRAG on H30g22).
    """
    key = f"{arm}-{corpus_id}"
    if key not in COST_KEYS_USD:
        raise ValueError(f"expected a cost key in {sorted(COST_KEYS_USD)}, found {key!r}")
    return key


def predicted_prompt_chars(sheets: int) -> int:
    """The ContextRAG prompt size the keys assume for a plant of `sheets` sheets."""
    return CHARS_PER_SHEET * sheets + PROMPT_FRAME_CHARS


def own_cap_usd(n_questions: int, key: str) -> float:
    """A run's own cap: questions x key x 1.5, never below five questions' cost."""
    if key not in COST_KEYS_USD:
        raise ValueError(f"expected a cost key in {sorted(COST_KEYS_USD)}, found {key!r}")
    return caps.run_cap_usd(n_questions, COST_KEYS_USD[key])


# ---- the estimate -----------------------------------------------------------------------------


def _ctx_key_usd(rung_id: str, rung_sheets: int, prompt_chars: Mapping[str, int] | None) -> float:
    """ContextRAG's key, scaled by real over predicted prompt chars when the real ones are known."""
    key = COST_KEYS_USD[cost_key("ctx", rung_id)]
    if prompt_chars is None:
        return key
    return key * prompt_chars[rung_id] / predicted_prompt_chars(rung_sheets)


def estimate(
    plan: P2LPlan, counts: Mapping[str, int], prompt_chars: Mapping[str, int] | None = None
) -> Estimate:
    """Expected spend from the question count of each rung.

    With `prompt_chars` (the measured ContextRAG prompt size per rung) this is the free
    re-estimate of P2LB: ContextRAG's keys are scaled by real over predicted chars.

    Raises:
        ValueError: a rung has no question count, or a ContextRAG rung has no prompt size.
    """
    _require_counts(plan, counts, prompt_chars)
    cascade = sum(
        counts[r.corpus_id] * COST_KEYS_USD[cost_key(arm, r.corpus_id)]
        for r in plan.rungs
        for arm in CASCADE_ARMS
    )
    contextrag = sum(
        counts[r.corpus_id] * _ctx_key_usd(r.corpus_id, r.predicted_sheets, prompt_chars)
        for r in plan.rungs
        if r.contextrag
    )
    return Estimate(cascade_usd=round(cascade, 4), contextrag_usd=round(contextrag, 4))


def _require_counts(
    plan: P2LPlan, counts: Mapping[str, int], prompt_chars: Mapping[str, int] | None
) -> None:
    missing = [r.corpus_id for r in plan.rungs if r.corpus_id not in counts]
    if missing:
        raise ValueError(f"expected a question count for every rung, missing {missing}")
    if prompt_chars is None:
        return
    unsized = [r.corpus_id for r in plan.rungs if r.contextrag and r.corpus_id not in prompt_chars]
    if unsized:
        raise ValueError(f"expected a prompt size for every ContextRAG rung, missing {unsized}")


def own_caps_total_usd(plan: P2LPlan, counts: Mapping[str, int]) -> float:
    """The sum of every run's own cap: the 'all runs hit their cap' worst case."""
    total = 0.0
    for rung in plan.rungs:
        arms = ARMS if rung.contextrag else CASCADE_ARMS
        total += sum(own_cap_usd(counts[rung.corpus_id], cost_key(a, rung.corpus_id)) for a in arms)
    return round(total, 4)


def require_within_ledger(estimate_usd: float) -> None:
    """The gate of P2LB: the (re-)estimate must fit the P2L ledger.

    Raises:
        LedgerExhausted: the estimate is above `P2L_LEDGER_CAP_USD`.
    """
    if estimate_usd > P2L_LEDGER_CAP_USD:
        raise LedgerExhausted(
            f"expected an estimate of at most ${P2L_LEDGER_CAP_USD:.2f}, found ${estimate_usd:.4f}"
        )


def window_problems(sizes: Sequence[PromptSize], plan: P2LPlan) -> list[str]:
    """The ContextRAG rungs whose prompt is unmeasured, over the window or past the price step.

    A prompt above the price step (272,000 tokens) would make the cost keys too low, so it counts.
    """
    measured = {size.corpus_id: size for size in sizes}
    problems = []
    for rung in (r for r in plan.rungs if r.contextrag):
        size = measured.get(rung.corpus_id)
        if size is None:
            problems.append(f"{rung.corpus_id}: no prompt size measured")
        elif not size.fits_window:
            problems.append(f"{rung.corpus_id}: ~{size.est_prompt_tokens} tokens exceed the window")
        elif size.above_price_step:
            problems.append(
                f"{rung.corpus_id}: ~{size.est_prompt_tokens} tokens pass the price step"
            )
    return problems


# ---- the ledgers and the run cap --------------------------------------------------------------


def p2l_spent_usd(root: Path) -> float:
    """What P2L has paid: every call file under `<root>/p2l/`, copies under `reports/` excluded."""
    return p2_ledger.spent_usd(root / P2L_FOLDER)


def p2l_left_usd(root: Path) -> float:
    """What the P2L ledger has left."""
    return round(P2L_LEDGER_CAP_USD - p2l_spent_usd(root), 6)


def runs_left_usd(root: Path) -> float:
    """What the registered root runs ledger has left (P1, P2 and P2L together)."""
    return round(ledger.RUNS_CAP_USD - ledger.runs_spent_usd(root), 6)


def run_cap_usd(own_cap: float, root: Path) -> float:
    """The run's own cap, cut to the P2L ledger left and to the root runs ledger left.

    Raises:
        LedgerExhausted: either ledger has nothing left.
    """
    p2l_left, runs_left = p2l_left_usd(root), runs_left_usd(root)
    if p2l_left <= 0:
        raise LedgerExhausted(
            f"expected money under the ${P2L_LEDGER_CAP_USD:.2f} P2L ledger, found ${p2l_left:.4f}"
        )
    if runs_left <= 0:
        raise LedgerExhausted(
            f"expected money under the ${ledger.RUNS_CAP_USD} runs ledger, found ${runs_left:.4f}"
        )
    return round(min(own_cap, p2l_left, runs_left), 6)


def resumed_run_cap_usd(own_cap: float, root: Path, run_dir: Path) -> float:
    """`run_cap_usd` for a resumed run: the harness counts the whole run, so add back its spend."""
    allowance = run_cap_usd(own_cap, root)
    calls = run_dir / "calls.jsonl"
    already = paid_usd_of_calls(calls) if calls.is_file() else 0.0
    return round(already + allowance, 6)


# ---- the ContextRAG guard ---------------------------------------------------------------------


def project_ctx_usd(
    n_target: int, spent_ref_usd: float, n_ref: int, chars_target: int, chars_ref: int
) -> float:
    """The target rung's ContextRAG spend: the reference's $/question, scaled by prompt chars."""
    if min(n_ref, chars_ref) < 1:
        raise ValueError(
            f"expected a reference with questions and chars, found {n_ref}, {chars_ref}"
        )
    return round(n_target * (spent_ref_usd / n_ref) * (chars_target / chars_ref), 6)


def check_ctx_projection(projected_usd: float, root: Path) -> float:
    """The guard before the dearest run: the projection must fit what both ledgers have left.

    Returns:
        The money left, in dollars.

    Raises:
        LedgerExhausted: the projection is above the money left.
    """
    left = min(p2l_left_usd(root), runs_left_usd(root))
    if projected_usd > left:
        raise LedgerExhausted(
            f"expected the projected ContextRAG spend to fit the ${left:.4f} left, "
            f"found ${projected_usd:.4f}"
        )
    return left
