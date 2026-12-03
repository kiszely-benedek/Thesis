"""Stage P2LH's money: the price above the model's step, the cost key, estimate and $8.25 ledger.

P2LH runs ContextRAG (the whole serialized plant in one prompt) on the 30-sheet rung H30g22 that
P2L left out (design `exp0009-p2lh-full-graph-h30.md` section 3, ADR-0073). That prompt is above
the 272,000-token **price step**: past it, the provider bills more per token, so P2L's cost keys
(measured below the step) would be too low. The cost key here uses the prices above the step.
"""

from __future__ import annotations

import math
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0001.prompt_size import PromptSize
from plantgraph.qa.exp0007.ctx_caps import COMPLETION_FACTOR, mean_completion_tokens
from plantgraph.qa.exp0008.ledger import LedgerExhausted, audit_spent_usd, paid_usd_of_calls
from plantgraph.qa.exp0009 import launcher_p2l_commands as base
from plantgraph.qa.exp0009 import launcher_p2l_money as p2l_inputs
from plantgraph.qa.exp0009 import ledger, p2_ledger

#: OpenRouter listing of `openai/gpt-6-luna`, read 2026-12-03: the override for >= 272,000 tokens
PROMPT_USD_PER_M_ABOVE_STEP = 0.25
COMPLETION_USD_PER_M_ABOVE_STEP = 0.75
P2LH_RUNG = "H30g22"
P2LH_FOLDER = "p2lh"
#: the P2L run whose mean completion length sets the answer length (doubled, as `ctx_caps` does)
REFERENCE_RUN = "L9-CTXH-H10g22"
#: X5's window wall W: a plant of this many sheets or more no longer fits the prompt window
WINDOW_WALL_SHEETS = 71
P2LH_LEDGER_CAP_USD = 8.25
CAP_MULTIPLIER = 1.2  # lower than P2L's 1.5: the price is read from the listing, not assumed
CAP_ROUND_USD = 0.05
ESTIMATE_FILE = "estimate.json"


class P2LHEstimate(BaseModel):
    """`p2lh/estimate.json`: what the one paid run is expected to cost, and why."""

    model_config = ConfigDict(frozen=True)

    rung: str
    n_questions: int
    prompt_tokens: int
    completion_tokens: float  # already multiplied by `COMPLETION_FACTOR`
    cost_key_usd: float
    estimate_usd: float
    own_cap_usd: float
    ledger_cap_usd: float = P2LH_LEDGER_CAP_USD


def cost_key_usd(prompt_tokens: int, completion_tokens: float) -> float:
    """Dollars one question costs above the price step, at the listed prices."""
    prompt = prompt_tokens * PROMPT_USD_PER_M_ABOVE_STEP
    completion = completion_tokens * COMPLETION_USD_PER_M_ABOVE_STEP
    return (prompt + completion) / 1_000_000


def own_cap_usd(n_questions: int, key_usd: float) -> float:
    """The run's own cap: 1.2 x questions x key, rounded up to the next $0.05."""
    raw = CAP_MULTIPLIER * n_questions * key_usd
    # round(.., 9) first, so 8.25 computed as 8.250000000000002 is not pushed up to 8.30
    return round(math.ceil(round(raw / CAP_ROUND_USD, 9)) * CAP_ROUND_USD, 6)


def window_problems(size: PromptSize) -> list[str]:
    """Why this rung's prompt may not be run: outside the window, or at or past the wall W."""
    problems = []
    if not size.fits_window:
        problems.append(f"{size.corpus_id}: ~{size.est_prompt_tokens} tokens exceed the window")
    if size.sheets >= WINDOW_WALL_SHEETS:
        problems.append(
            f"{size.corpus_id}: {size.sheets} sheets reach the wall W = {WINDOW_WALL_SHEETS}"
        )
    return problems


def build_estimate(
    size: PromptSize, n_questions: int, reference_completion_tokens: float
) -> P2LHEstimate:
    """The estimate from the measured prompt, the question count and the reference answer length.

    Raises:
        ValueError: the prompt does not fit the window, or the rung is at or past the wall W.
    """
    problems = window_problems(size)
    if problems:
        raise ValueError("expected a prompt that fits the window, found: " + "; ".join(problems))
    completion = COMPLETION_FACTOR * reference_completion_tokens
    key = cost_key_usd(size.est_prompt_tokens, completion)
    return P2LHEstimate(
        rung=size.corpus_id,
        n_questions=n_questions,
        prompt_tokens=size.est_prompt_tokens,
        completion_tokens=completion,
        cost_key_usd=round(key, 6),
        estimate_usd=round(n_questions * key, 4),
        own_cap_usd=own_cap_usd(n_questions, key),
    )


def estimate_from_files(root: Path) -> P2LHEstimate:
    """`build_estimate` on the real P2L inputs under `root` (read-only)."""
    sizes = {s.corpus_id: s for s in p2l_inputs.prompt_sizes_of(root)}
    if P2LH_RUNG not in sizes:
        raise ValueError(f"expected a prompt size for {P2LH_RUNG}, found {sorted(sizes)}")
    reference = base.ladder_root(root) / "runs" / REFERENCE_RUN
    return build_estimate(
        sizes[P2LH_RUNG],
        p2l_inputs.n_questions(root, P2LH_RUNG),
        mean_completion_tokens(reference),
    )


# ---- the ledgers and the run cap --------------------------------------------------------------


def p2lh_spent_usd(root: Path) -> float:
    """What P2LH has paid: every call file under `<root>/p2lh/`."""
    return p2_ledger.spent_usd(root / P2LH_FOLDER)


def p2lh_left_usd(root: Path) -> float:
    """What the P2LH ledger has left."""
    return round(P2LH_LEDGER_CAP_USD - p2lh_spent_usd(root), 6)


def run_cap_usd(own_cap: float, root: Path) -> float:
    """The run's own cap, cut to the P2LH ledger left (it is outside the registered runs ledger).

    Raises:
        LedgerExhausted: the P2LH ledger has nothing left.
    """
    left = p2lh_left_usd(root)
    if left <= 0:
        raise LedgerExhausted(
            f"expected money under the ${P2LH_LEDGER_CAP_USD:.2f} P2LH ledger, found ${left:.4f}"
        )
    return round(min(own_cap, left), 6)


def resumed_run_cap_usd(own_cap: float, root: Path, run_dir: Path) -> float:
    """`run_cap_usd` for a resumed run: the harness counts the whole run, so add back its spend."""
    allowance = run_cap_usd(own_cap, root)
    calls = run_dir / "calls.jsonl"
    already = paid_usd_of_calls(calls) if calls.is_file() else 0.0
    return round(already + allowance, 6)


def program_totals_usd(root: Path) -> tuple[float, float]:
    """The program total (runs plus audit) with P2LH and without it.

    The root runs ledger counts every call file under `root`, so P2LH's spend is already in it.
    """
    with_p2lh = ledger.runs_spent_usd(root) + audit_spent_usd(root)
    return round(with_p2lh, 4), round(with_p2lh - p2lh_spent_usd(root), 4)
