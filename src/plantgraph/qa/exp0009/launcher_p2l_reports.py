"""The report commands of the P2L launcher: `ladder-report` and `p2l-summary`."""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.qa.exp0009 import launcher_p2l_commands as base
from plantgraph.qa.exp0009 import p2l_report, p2l_summary

INPUTS_FOLDER = "inputs_p2l"
WALLS_FILE = Path("p2l") / "walls" / "prompt_size.json"


def cmd_ladder_report(args: argparse.Namespace) -> None:
    """Write the ladder report (X1-X6, figure CSVs) into `--out`, relative to the root."""
    settings = p2l_report.LadderSettings(
        ladder_root=base.ladder_root(args.root),
        out_dir=args.root / args.out,
        ctx_policy_dir=args.root / INPUTS_FOLDER,
        walls_file=args.root / WALLS_FILE,
    )
    report, paths = p2l_report.write_p2l_report(settings)
    print("\n".join(f"wrote {path}" for path in paths))
    print("\n".join(f"{c.id} {c.verdict}: {c.value}" for c in report.claims))


def cmd_p2l_summary(args: argparse.Namespace) -> None:
    """Write `reports/p2l/summary.{md,json}` from the finished ladder report."""
    summary = p2l_summary.summary_from_root(args.root, args.v21_report)
    paths = p2l_summary.write_summary(summary, args.root / "reports" / "p2l")
    print("\n".join(f"wrote {path}" for path in paths))
