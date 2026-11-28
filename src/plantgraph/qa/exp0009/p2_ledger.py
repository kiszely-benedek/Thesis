"""Stage P2's spend ledger: an $8.00 hard cap over the calls under `p2/` (design §7).

Reuses EXP-0009's `runs_spent_usd` (which skips copies under `reports/` and `audit/`) and EXP-0008's
`LedgerExhausted`. Every function takes the ledger folder and the cap as arguments, so a later stage
(the ladder, which writes under `p2l/`) keeps its own independent ledger with the same code.
"""

from __future__ import annotations

from pathlib import Path

from plantgraph.qa.exp0008.ledger import LedgerExhausted, paid_usd_of_calls
from plantgraph.qa.exp0009.ledger import runs_spent_usd

P2_LEDGER_CAP_USD = 8.00


def spent_usd(ledger_root: Path) -> float:
    """What every call file under `ledger_root` paid (model calls not served from the cache)."""
    return runs_spent_usd(ledger_root)


def run_cap_usd(
    own_cap_usd: float, ledger_root: Path, step_dir: Path, ceiling_usd: float, ledger_cap_usd: float
) -> float:
    """The run's cap cut to what the step ceiling and the ledger still allow.

    Raises:
        LedgerExhausted: the step or the ledger has nothing left.
    """
    step_left = ceiling_usd - spent_usd(step_dir)
    ledger_left = ledger_cap_usd - spent_usd(ledger_root)
    if step_left <= 0:
        raise LedgerExhausted(
            f"expected money under the step ceiling ${ceiling_usd:.2f}, found ${step_left:.4f}"
        )
    if ledger_left <= 0:
        raise LedgerExhausted(
            f"expected money under the ${ledger_cap_usd:.2f} ledger, found ${ledger_left:.4f}"
        )
    return round(min(own_cap_usd, step_left, ledger_left), 6)


def resumed_run_cap_usd(
    own_cap_usd: float,
    ledger_root: Path,
    step_dir: Path,
    ceiling_usd: float,
    ledger_cap_usd: float,
    run_dir: Path,
) -> float:
    """`run_cap_usd` for a resumed run: what it already spent plus the new allowance.

    The harness counts a run's whole spend against its cap, so the earlier spend is added back.
    """
    allowance = run_cap_usd(own_cap_usd, ledger_root, step_dir, ceiling_usd, ledger_cap_usd)
    calls = run_dir / "calls.jsonl"
    already = paid_usd_of_calls(calls) if calls.is_file() else 0.0
    return round(already + allowance, 6)


def plant_spend_usd(e2e_dir: Path, v_id: str) -> float:
    """What the end-to-end runs of one V corpus paid, over every arm and both tiers."""
    files = sorted(e2e_dir.glob(f"*/live/runs/E2E-*-{v_id}-*/calls.jsonl"))
    return sum(paid_usd_of_calls(f) for f in files)


def project_remaining_usd(first_plant_spend_usd: float, n_plants: int) -> float:
    """What the other plants will cost if each costs what the first did."""
    return round(first_plant_spend_usd * (n_plants - 1), 6)


def check_e2e_projection(
    e2e_dir: Path, v_id: str, n_plants: int, ceiling_usd: float
) -> tuple[float, float]:
    """The guard after plant 1: the remaining plants' projected spend must fit the ceiling left.

    Returns:
        (projected spend of the other plants, ceiling left) in dollars.

    Raises:
        LedgerExhausted: the projection exceeds the ceiling left.
    """
    first = plant_spend_usd(e2e_dir, v_id)
    projected = project_remaining_usd(first, n_plants)
    left = round(ceiling_usd - spent_usd(e2e_dir), 6)
    if projected > left:
        raise LedgerExhausted(
            f"expected the other {n_plants - 1} plants to fit the ${left:.2f} ceiling left, "
            f"found a projection of ${projected:.2f} from {v_id}'s ${first:.4f}"
        )
    return projected, left


def summary_line(ledger_root: Path, ledger_cap_usd: float) -> str:
    """One line: what the ledger has spent and what is left."""
    spent = spent_usd(ledger_root)
    return f"P2 ${spent:.4f} of ${ledger_cap_usd:.2f} (left ${ledger_cap_usd - spent:.4f})"
