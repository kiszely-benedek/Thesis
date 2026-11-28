"""The report commands of the P2 launcher: `identity-report` and `p2-summary` (stage P2END)."""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.exp0004.e2e_report_models import E2EReport
from plantgraph.qa.exp0009 import identity_report, p2_caps, p2_ledger, p2_plan, p2_summary
from plantgraph.qa.exp0009 import launcher_p2_commands as base
from plantgraph.qa.exp0009.launcher_p2_money import STEP_DIRS, state_dir
from plantgraph.qa.exp0009.p2_summary_render import render_summary

V21_REPORT = Path("data/runs/exp0008/reports/e2e/report.json")


def _reports(root: Path) -> Path:
    return root / "reports" / "p2"


def cmd_identity_report(args: argparse.Namespace) -> None:
    """Write the E1-E4 report: plain = P1c's `S9-*` runs, V = the three resolver arms."""
    plan = p2_plan.read_p2_plan(base.plan_path(args.root))
    report = identity_report.build_identity_report(
        identity_report.p1c_plain(args.root),
        args.root / "p2" / "identity" / "e2e",
        args.root / "p2" / "identity" / "source",
        [(s.plant_id, s.v_id) for s in plan.identity],
        args.headline_n,
    )
    out = args.out or _reports(args.root) / "e2e"
    identity_report.write_identity_report(report, out)
    print(f"wrote {out / 'report.md'} and {out / 'report.json'}")


def _read_report(path: Path) -> E2EReport:
    return E2EReport.model_validate_json(path.read_text(encoding="utf-8"))


def cmd_p2_summary(args: argparse.Namespace) -> None:
    """Write `reports/p2/summary.md` and `summary.json` from the reports and the P2 folders."""
    root = args.root
    plan = p2_plan.read_p2_plan(base.plan_path(root))
    log = root / p2_caps.LOG_FILE
    summary = p2_summary.build_p2_summary(
        identity=_read_report(_reports(root) / "e2e" / "report.json"),
        v21=_read_report(args.v21_report),
        decider_dirs=[base.deciders_dir(root, s.v_id) for s in plan.identity],
        ledger_root=root / "p2",
        step_dirs={step: root / folder for step, folder in STEP_DIRS.items()},
        state_dir=state_dir(root),
        log_text=log.read_text(encoding="utf-8") if log.is_file() else "",
        whole_root=root,
        ledger_cap_usd=p2_ledger.P2_LEDGER_CAP_USD,
    )
    out = _reports(root)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text(render_summary(summary), encoding="utf-8")
    (out / "summary.json").write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    print(f"wrote {out / 'summary.md'} and {out / 'summary.json'}")
