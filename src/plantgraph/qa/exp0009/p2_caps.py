"""Stage P2's money rules: cost keys, step ceilings, and how a ceiling may be raised (design §7).

A **step ceiling** is the most one step (P2D: the model's identity decisions, P2E: the end-to-end
runs) may spend. The defaults below are code constants, frozen with the rest of the code before the
first paid call. A raise is written to `state/p2_ceilings.json`, which the freeze does not hash, so
the main session can unblock a stop without editing frozen code, but never beyond the ledger cap.
Functions take the cap as an argument so a later stage can use its own.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0008.caps import SAFETY_FACTOR
from plantgraph.qa.exp0009 import caps

#: P1c's measured dollars per scope-R question at 1,000 sheets, A2 (design §7)
P2_COST_PER_QUESTION_USD = {"cyp": 0.000631, "ag": 0.001434}
#: the p90 price of one small model call: EXP-0004's `run_p3.sh`, kept as EXP-0008 used it
D4_CALL_USD = 0.000171
#: step -> ceiling in dollars (P2D: design line 776; P2E: 1.5 x the $3.14 estimate)
P2_STEP_CEILING_USD = {"P2D": 0.50, "P2E": 4.71}
#: P2D's estimate: EXP-0008's D4 spend on the same five plants' v2.1 twins (design §7)
P2D_ESTIMATE_USD = 0.28
#: EXP-0008 P4's spend per resolver arm as a share of a full-miss run, (Cypher, agent): the $ spent
#: divided by questions x EXP-0008's key (design §7, "Basis"); P2E rescales them.
EXP0008_SPEND_SHARE = {"d0": (0.149, 0.455), "d2": (0.173, 0.423), "d4": (0.161, 0.770)}
#: scope-R questions asked over the five plants (5 x 235)
QUESTIONS_ALL_PLANTS = 1175
CEILINGS_FILE = "p2_ceilings.json"
LOG_FILE = "run_p2.log"


class CeilingRaise(BaseModel):
    """One recorded raise: which step, to what, why, and when."""

    model_config = ConfigDict(frozen=True)

    step: str
    to_usd: float
    reason: str
    at: str


class CeilingState(BaseModel):
    """The content of `state/p2_ceilings.json`: the raised ceilings and the raises' history."""

    model_config = ConfigDict(frozen=True)

    ceilings: dict[str, float] = {}
    raises: list[CeilingRaise] = []


def cost_per_question_usd(tier: str) -> float:
    """The identity arm's dollars per question for `cyp` or `ag`.

    Raises:
        ValueError: an unknown tier.
    """
    if tier not in P2_COST_PER_QUESTION_USD:
        raise ValueError(f"expected a tier in {sorted(P2_COST_PER_QUESTION_USD)}, found {tier!r}")
    return P2_COST_PER_QUESTION_USD[tier]


def run_cap(n_questions: int, tier: str) -> float:
    """A run's own cap: questions x key x 1.5, never below five questions' cost."""
    return caps.run_cap_usd(n_questions, cost_per_question_usd(tier))


def p2e_estimate_usd() -> float:
    """P2E's expected spend (design: $3.14): all questions at their key, times the spend shares."""
    cyp_share = sum(cyp for cyp, _ in EXP0008_SPEND_SHARE.values())
    ag_share = sum(ag for _, ag in EXP0008_SPEND_SHARE.values())
    cyp_full = QUESTIONS_ALL_PLANTS * P2_COST_PER_QUESTION_USD["cyp"]
    ag_full = QUESTIONS_ALL_PLANTS * P2_COST_PER_QUESTION_USD["ag"]
    return math.ceil((cyp_full * cyp_share + ag_full * ag_share) * 100) / 100  # up to the cent


def d4_own_cap(n_candidates: int) -> float:
    """D4's own cap, EXP-0008's rule: 1.5 x candidate pairs x the p90 call price, to 0.0001."""
    return round(SAFETY_FACTOR * n_candidates * D4_CALL_USD, 4)


def read_state(state_dir: Path) -> CeilingState:
    """The ceiling state; empty when nothing was ever raised."""
    path = state_dir / CEILINGS_FILE
    if not path.is_file():
        return CeilingState()
    return CeilingState.model_validate_json(path.read_text(encoding="utf-8"))


def effective_ceilings(state_dir: Path) -> dict[str, float]:
    """The frozen defaults, replaced by any raised value."""
    return {**P2_STEP_CEILING_USD, **read_state(state_dir).ceilings}


def ceiling_of(state_dir: Path, step: str) -> float:
    """One step's effective ceiling.

    Raises:
        ValueError: an unknown step.
    """
    ceilings = effective_ceilings(state_dir)
    if step not in ceilings:
        raise ValueError(f"expected a step in {sorted(ceilings)}, found {step!r}")
    return ceilings[step]


def check_raise(
    current: Mapping[str, float], step: str, to_usd: float, ledger_cap_usd: float
) -> None:
    """A raise must name a known step, not undercut the frozen default, and keep the sum in the cap.

    Raises:
        ValueError: any of the three rules is broken.
    """
    if step not in P2_STEP_CEILING_USD:
        raise ValueError(f"expected a step in {sorted(P2_STEP_CEILING_USD)}, found {step!r}")
    if to_usd < P2_STEP_CEILING_USD[step]:
        raise ValueError(
            f"expected a {step} ceiling of at least its frozen default "
            f"${P2_STEP_CEILING_USD[step]:.2f}, found ${to_usd:.2f}"
        )
    total = round(sum({**current, step: to_usd}.values()), 6)
    if total > ledger_cap_usd:
        raise ValueError(
            f"expected the ceilings to sum to at most the ledger cap ${ledger_cap_usd:.2f}, "
            f"found ${total:.2f} with {step} at ${to_usd:.2f}"
        )


def _note_line(stage: str, detail: str) -> str:
    """One `run_p2.log` event line, in the shell's `event` format."""
    return f"=== {datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')} {stage} NOTE {detail}\n"


def raise_ceiling(
    state_dir: Path, step: str, to_usd: float, reason: str, ledger_cap_usd: float, log: Path
) -> CeilingState:
    """Record a raise in `state_dir` and an event NOTE in `log`; return the new state.

    Raises:
        ValueError: the raise breaks a rule of `check_raise`, or `reason` is empty.
    """
    if not reason.strip():
        raise ValueError("expected a reason for the ceiling raise, found an empty text")
    state = read_state(state_dir)
    check_raise(effective_ceilings(state_dir), step, to_usd, ledger_cap_usd)
    record = CeilingRaise(
        step=step, to_usd=to_usd, reason=reason, at=datetime.now(UTC).isoformat(timespec="seconds")
    )
    new = CeilingState(ceilings={**state.ceilings, step: to_usd}, raises=[*state.raises, record])
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / CEILINGS_FILE).write_text(new.model_dump_json(indent=1) + "\n", encoding="utf-8")
    with log.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(_note_line("P2", f"ceiling {step} raised to ${to_usd:.2f}: {reason}"))
    return new
