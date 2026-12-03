"""`python -m plantgraph.qa.exp0009.launcher_p2lh <command>`: the helpers of `run_p2lh.sh`.

Stage P2LH runs the full graph (ContextRAG high) on the 30-sheet rung and compares it with the agent
(design `exp0009-p2lh-full-graph-h30.md`). The shell sequences the work; every decision that needs
arithmetic or parsing is a command here, so it has a test. A failing command prints
`ERROR: <what was expected, found>` on stderr and exits 1.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from plantgraph.qa.exp0008.ledger import LedgerExhausted
from plantgraph.qa.exp0009 import launcher_p2l_commands as base
from plantgraph.qa.exp0009 import p2lh_money as money
from plantgraph.qa.exp0009 import p2lh_report as report
from plantgraph.qa.exp0009.p2l_report import P2L_LADDER_IDS

ROOT = Path("data/runs/exp0009")
INPUTS_FOLDER = "inputs_p2l"
WALLS_FILE = Path("p2l") / "walls" / "prompt_size.json"
REPORT_FOLDER = Path("reports") / "p2lh"
Handler = Callable[[argparse.Namespace], None]
type Sub = argparse._SubParsersAction[argparse.ArgumentParser]


def cmd_estimate(args: argparse.Namespace) -> None:
    """Print the estimate and gate it (`--write`: also record `p2lh/estimate.json`, once)."""
    record = money.estimate_from_files(args.root)
    print(
        f"estimate P2LH: {record.n_questions} questions on {record.rung}, "
        f"{record.prompt_tokens} prompt tokens + {record.completion_tokens:.0f} completion tokens "
        f"each, key ${record.cost_key_usd:.6f}, estimate ${record.estimate_usd:.4f}, "
        f"own cap ${record.own_cap_usd:.2f}, ledger ${record.ledger_cap_usd:.2f}"
    )
    if record.own_cap_usd > money.P2LH_LEDGER_CAP_USD:
        raise LedgerExhausted(
            f"expected an own cap of at most ${money.P2LH_LEDGER_CAP_USD:.2f}, "
            f"found ${record.own_cap_usd:.2f}"
        )
    if args.write:
        _write_once(
            args.root / money.P2LH_FOLDER / money.ESTIMATE_FILE, record.model_dump_json(indent=2)
        )


def _write_once(path: Path, text: str) -> None:
    """Write the record; a second write is fine only if it says the same."""
    if path.is_file():
        if path.read_text(encoding="utf-8").strip() != text.strip():
            raise FileExistsError(f"expected {path} to be written once, found different content")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def cmd_cost_key(args: argparse.Namespace) -> None:
    """Print the dollars per question the full graph is expected to cost on H30g22."""
    print(money.estimate_from_files(args.root).cost_key_usd)


def cmd_run_cap(args: argparse.Namespace) -> None:
    """Print the run's cap: 1.2 x estimate up to $0.05, cut to the ledger (`--run-dir`: resume)."""
    own = money.estimate_from_files(args.root).own_cap_usd
    if args.run_dir is None:
        print(money.run_cap_usd(own, args.root))
    else:
        print(money.resumed_run_cap_usd(own, args.root, args.run_dir))


def cmd_spent(args: argparse.Namespace) -> None:
    """Print the P2LH spend and ledger, and the program total with and without P2LH."""
    spent, cap = money.p2lh_spent_usd(args.root), money.P2LH_LEDGER_CAP_USD
    with_p2lh, without = money.program_totals_usd(args.root)
    print(f"P2LH ${spent:.4f} of ${cap:.2f} (left ${cap - spent:.4f})")
    print(f"program ${with_p2lh:.4f} with P2LH, ${without:.4f} without it (PREREG A cap $35.00)")


def cmd_report(args: argparse.Namespace) -> None:
    """Write the P2LH report into `--out` (relative to the root; `--rungs` for a smoke)."""
    settings = report.P2LHSettings(
        ladder_root=base.ladder_root(args.root),
        p2lh_runs=args.root / money.P2LH_FOLDER / "runs",
        out_dir=args.out if args.out.is_absolute() else args.root / args.out,
        ctx_policy_dir=args.root / INPUTS_FOLDER,
        walls_file=args.root / WALLS_FILE if (args.root / WALLS_FILE).is_file() else None,
        rung_ids=tuple(args.rungs) if args.rungs else P2L_LADDER_IDS,
    )
    result, paths = report.write_p2lh_report(settings)
    print("\n".join(f"wrote {path}" for path in paths))
    print(f"self-check {result.self_check.verdict}")


def _add(sub: Sub, name: str, handler: Handler) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=(handler.__doc__ or "").split("\n")[0])
    parser.set_defaults(handler=handler)
    parser.add_argument("--root", type=Path, default=ROOT)
    return parser


def build_parser() -> argparse.ArgumentParser:
    """The command-line parser (exposed for the tests)."""
    parser = argparse.ArgumentParser(
        prog="python -m plantgraph.qa.exp0009.launcher_p2lh", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _add(sub, "estimate", cmd_estimate).add_argument("--write", action="store_true")
    _add(sub, "cost-key", cmd_cost_key)
    _add(sub, "run-cap", cmd_run_cap).add_argument("--run-dir", type=Path, help="when resuming it")
    _add(sub, "spent", cmd_spent)
    p = _add(sub, "report", cmd_report)
    p.add_argument("--out", type=Path, default=REPORT_FOLDER, help="relative to the root")
    p.add_argument("--rungs", nargs="+", help="default: the four P2L rungs")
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
