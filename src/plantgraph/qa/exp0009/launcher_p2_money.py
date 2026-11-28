"""The money commands of the P2 launcher: caps, estimate, ledger, ceiling raise, guard, D4 gate.

Folder names follow design §5. The P2 ledger counts everything under `p2/`; a step's spend is
counted under its own folder (P2D: the deciders, P2E: the end-to-end runs).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.exp0004 import storage
from plantgraph.exp0004.d4_commands import PARSE_FAILURE_LIMIT
from plantgraph.exp0004.deciders import DeciderRun
from plantgraph.qa.exp0009 import launcher_p2_commands as base
from plantgraph.qa.exp0009 import p2_caps, p2_plan
from plantgraph.qa.exp0009 import p2_ledger as money

STEP_DIRS = {"P2D": Path("p2/identity/deciders"), "P2E": Path("p2/identity/e2e")}


def state_dir(root: Path) -> Path:
    """`state/`, where the ceiling raises live."""
    return root / "state"


def _step_money(root: Path, step: str) -> tuple[Path, float]:
    """The step's folder and its effective ceiling."""
    return root / STEP_DIRS[step], p2_caps.ceiling_of(state_dir(root), step)


def _cut_cap(args: argparse.Namespace, own_cap: float, step: str) -> float:
    step_dir, ceiling = _step_money(args.root, step)
    ledger_root = args.root / "p2"
    run_dir = getattr(args, "run_dir", None)
    if run_dir is None:
        return money.run_cap_usd(own_cap, ledger_root, step_dir, ceiling, money.P2_LEDGER_CAP_USD)
    return money.resumed_run_cap_usd(
        own_cap, ledger_root, step_dir, ceiling, money.P2_LEDGER_CAP_USD, run_dir
    )


def cmd_run_cap(args: argparse.Namespace) -> None:
    """Print an end-to-end run's cap: questions x key x 1.5, cut to the P2E ceiling and ledger."""
    n = len(args.questions.read_text(encoding="utf-8").splitlines())
    print(_cut_cap(args, p2_caps.run_cap(n, args.tier), "P2E"))


def cmd_d4_cap(args: argparse.Namespace) -> None:
    """Print D4's cap for a corpus: 1.5 x candidates x the p90 call price, cut as `run-cap` is."""
    print(_cut_cap(args, p2_caps.d4_own_cap(args.candidates), "P2D"))


def _balance_text(args: argparse.Namespace) -> str:
    return "not read" if args.balance_usd is None else f"${args.balance_usd:.2f}"


def cmd_estimate(args: argparse.Namespace) -> None:
    """Print the event NOTE before the paid steps: estimate, ceilings, ledger, balance."""
    ceilings = p2_caps.effective_ceilings(state_dir(args.root))
    d4, e2e = p2_caps.P2D_ESTIMATE_USD, p2_caps.p2e_estimate_usd()
    print(
        f"estimate P2: P2D ${d4:.2f} (ceiling ${ceilings['P2D']:.2f}) + P2E ${e2e:.2f} "
        f"(ceiling ${ceilings['P2E']:.2f}) = ${d4 + e2e:.2f}; "
        f"{money.summary_line(args.root / 'p2', money.P2_LEDGER_CAP_USD)}; "
        f"balance {_balance_text(args)}"
    )


def cmd_spent(args: argparse.Namespace) -> None:
    """Print what P2 has paid and what is left of its ledger."""
    print(money.summary_line(args.root / "p2", money.P2_LEDGER_CAP_USD))


def cmd_raise_ceiling(args: argparse.Namespace) -> None:
    """Raise a step ceiling within the $8.00 cap; record it in `state/` and as a NOTE."""
    state = p2_caps.raise_ceiling(
        state_dir(args.root), args.step, args.to, args.reason, money.P2_LEDGER_CAP_USD,
        args.root / p2_caps.LOG_FILE,
    )  # fmt: skip
    print(f"ceilings now {state.ceilings}")


def cmd_project_e2e(args: argparse.Namespace) -> None:
    """The guard after plant 1: the other plants, at its spend, must fit the P2E ceiling left."""
    e2e_dir, ceiling = _step_money(args.root, "P2E")
    n_plants = len(p2_plan.read_p2_plan(base.plan_path(args.root)).identity)
    projected, left = money.check_e2e_projection(e2e_dir, args.v, n_plants, ceiling)
    print(f"projected ${projected:.2f} for the other plants, P2E ceiling left ${left:.2f}")


def cmd_d4_gate(args: argparse.Namespace) -> None:
    """Gate: D4's parse-failure rate on the V corpus is within the registered limit."""
    run = storage.read_model(
        storage.decision_path(base.deciders_dir(args.root, args.v), "d4"), DeciderRun
    )
    rate = None if run.llm is None else run.llm.parse_failure_rate
    if rate is None or rate > PARSE_FAILURE_LIMIT:
        raise ValueError(
            f"expected D4's parse-failure rate on {args.v} to be at most {PARSE_FAILURE_LIMIT}, "
            f"found {rate}"
        )
    print(f"{args.v}: parse-failure rate {rate} (limit {PARSE_FAILURE_LIMIT})")
