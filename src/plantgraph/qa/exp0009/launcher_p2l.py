"""`python -m plantgraph.qa.exp0009.launcher_p2l <command>`: the helpers of `run_p2l.sh`.

Stage P2L runs the ladder (design `exp0009-p2l-ladder.md`). The shell scripts sequence work;
every decision that needs arithmetic, hashing or parsing is a command here, so it has a test.
This holds the free path (plan, rung list, build, question drop, common scope), the money
commands (run cap, estimate, guard, ledger), the freeze commands (readiness, E12, D12) and the
report commands (ladder report, summary). A failing
command prints `ERROR: <what was expected, found>` on stderr and exits 1.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from plantgraph.qa.exp0009 import launcher_p2l_commands as c
from plantgraph.qa.exp0009 import launcher_p2l_freeze as freeze
from plantgraph.qa.exp0009 import launcher_p2l_money as money
from plantgraph.qa.exp0009 import launcher_p2l_reports as reports

ROOT = Path("data/runs/exp0009")
V21_REPORT = Path("data/runs/exp0008/reports/ladder/report.json")
Handler = Callable[[argparse.Namespace], None]
type Sub = argparse._SubParsersAction[argparse.ArgumentParser]


def _add(sub: Sub, name: str, handler: Handler) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=(handler.__doc__ or "").split("\n")[0])
    parser.set_defaults(handler=handler)
    parser.add_argument("--root", type=Path, default=ROOT)
    return parser


def _free_path(sub: Sub) -> None:
    p = _add(sub, "p2l-plan", c.cmd_p2l_plan)
    p.add_argument("--check", action="store_true", help="compare with the written file")
    p = _add(sub, "rung-list", c.cmd_rung_list)
    p.add_argument("--contextrag", action="store_true", help="only the ContextRAG rungs")
    for name, handler in (("ladder-build", c.cmd_ladder_build), ("ladder-drop", c.cmd_ladder_drop)):
        _add(sub, name, handler).add_argument("--rung", required=True, help="e.g. H3g22")
    _add(sub, "ladder-common", c.cmd_ladder_common)
    _add(sub, "wall-plants", c.cmd_wall_plants)


def _money_path(sub: Sub) -> None:
    p = _add(sub, "run-cap", money.cmd_run_cap)
    p.add_argument("--rung", required=True, help="e.g. H3g22")
    p.add_argument("--arm", required=True, choices=("cyp", "ag", "ctx"))
    p.add_argument("--run-dir", type=Path, help="the run's folder, when resuming it")
    p = _add(sub, "cost-key", money.cmd_cost_key)
    p.add_argument("--rung", required=True, help="e.g. H3g22")
    p.add_argument("--arm", required=True, choices=("cyp", "ag", "ctx"))
    _add(sub, "prompt-gate", money.cmd_prompt_gate)
    _add(sub, "estimate", money.cmd_estimate)
    p = _add(sub, "project-ctx", money.cmd_project_ctx)
    p.add_argument("--target", default="H10g22", help="the rung to project")
    p.add_argument("--reference", default="H3g22", help="the rung whose spend is measured")
    _add(sub, "spent", money.cmd_spent)


def _freeze_path(sub: Sub) -> None:
    p = _add(sub, "readiness", freeze.cmd_readiness)
    p.add_argument("--smoke-passed", type=Path, help="default: <root>/SMOKE_P2L_PASSED")
    _add(sub, "freeze", freeze.cmd_freeze)
    _add(sub, "d12", freeze.cmd_d12)


def _report_path(sub: Sub) -> None:
    p = _add(sub, "ladder-report", reports.cmd_ladder_report)
    p.add_argument("--out", type=Path, required=True, help="relative to the root")
    p = _add(sub, "p2l-summary", reports.cmd_p2l_summary)
    p.add_argument("--v21-report", type=Path, default=V21_REPORT, help="EXP-0008's report.json")


def build_parser() -> argparse.ArgumentParser:
    """The command-line parser (exposed for the tests)."""
    parser = argparse.ArgumentParser(
        prog="python -m plantgraph.qa.exp0009.launcher_p2l", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _free_path(sub)
    _money_path(sub)
    _freeze_path(sub)
    _report_path(sub)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; print a failure as `ERROR: ...` and return 1."""
    args = build_parser().parse_args(argv)
    try:
        args.handler(args)
    except (ValueError, KeyError, FileNotFoundError, FileExistsError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
