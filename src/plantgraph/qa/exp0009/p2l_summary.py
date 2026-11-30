"""Build `reports/p2l/summary.{md,json}`: the ladder's rungs, X1-X6, v2.1 against v2.2, money, time.

Everything is read with `model_validate_json` from the report files, never parsed back out of
Markdown. `build_summary` takes finished objects, so a test can stand EXP-0008's ladder report in
for P2L's. The Markdown is in `p2l_summary_render`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

from plantgraph.qa.exp0001.report_models import SCOPE_ALL, SCOPE_COMMON, ArmCell, LadderReport
from plantgraph.qa.exp0008.ledger import audit_spent_usd
from plantgraph.qa.exp0009 import ledger, p2_ledger, p2l_money
from plantgraph.qa.exp0009.p2_summary import stage_hours
from plantgraph.qa.exp0009.p2l_report import CASCADE_POLICY, P2L_PREFIX
from plantgraph.qa.exp0009.p2l_summary_models import (
    BANNER,
    ClaimLine,
    P2LSummary,
    RungLine,
    RunSpend,
    StageTime,
    VersionClaim,
    VersionRung,
)
from plantgraph.qa.exp0009.p2l_summary_render import render_summary

CTX, AGENT, CYPHER = "ctx-high", "ag", "cyp"
LOG_FILE = "run_p2l.log"
ESTIMATE_FILE = Path("p2l") / "estimate.json"


def _cell(report: LadderReport, corpus_id: str, arm: str, scope: str) -> ArmCell | None:
    for cell in report.cells:
        if (cell.corpus_id, cell.policy, cell.scope) == (corpus_id, arm, scope):
            return cell
    return None


def _acc(report: LadderReport, corpus_id: str, arm: str) -> float | None:
    cell = _cell(report, corpus_id, arm, SCOPE_COMMON)
    return None if cell is None else cell.acc_at_120.estimate


def _ratio(top: float | None, bottom: float | None) -> float | None:
    if top is None or not bottom:
        return None
    return top / bottom


def _rung_line(report: LadderReport, corpus_id: str) -> RungLine:
    size = next(s for s in report.sizes if s.corpus_id == corpus_id)
    ctx = _cell(report, corpus_id, CTX, SCOPE_ALL)
    cascade = _cell(report, corpus_id, CASCADE_POLICY, SCOPE_ALL)
    any_all = ctx or cascade
    common = _cell(report, corpus_id, CASCADE_POLICY, SCOPE_COMMON)
    return RungLine(
        corpus_id=corpus_id,
        sheets=size.n_sheets,
        n_all=any_all.n if any_all else 0,
        n_common=common.n if common else 0,
        acc_contextrag=_acc(report, corpus_id, CTX),
        acc_cascade=_acc(report, corpus_id, CASCADE_POLICY),
        acc_agent=_acc(report, corpus_id, AGENT),
        acc_cypher=_acc(report, corpus_id, CYPHER),
        cost_contextrag_usd=ctx.cost_mean if ctx else None,
        cost_cascade_usd=cascade.cost_mean if cascade else None,
        cost_ratio=_ratio(ctx and ctx.cost_mean, cascade and cascade.cost_mean),
        latency_ratio=_ratio(ctx and ctx.latency_median, cascade and cascade.latency_median),
        prompt_chars=size.ctx_prompt_chars,
        prompt_tokens=size.ctx_prompt_tokens_median,
    )


def rung_lines(report: LadderReport) -> list[RungLine]:
    """One line per rung, in ladder order."""
    return [_rung_line(report, size.corpus_id) for size in report.sizes]


def claim_lines(report: LadderReport) -> list[ClaimLine]:
    """X1-X6 verbatim, each rung id followed by its realized sheets."""
    sheets = {s.corpus_id: s.n_sheets for s in report.sizes}
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, sheets)) + r")\b")

    def with_sheets(match: re.Match[str]) -> str:
        return f"{match.group(1)} ({sheets[match.group(1)]} sheets)"

    return [
        ClaimLine(id=c.id, verdict=c.verdict, value=pattern.sub(with_sheets, c.value))
        for c in report.claims
    ]


def version_rungs(v22: LadderReport, v21: LadderReport) -> list[VersionRung]:
    """Rung by rung (same position in the ladder), v2.1 beside v2.2."""
    rows = []
    for new, old in zip(v22.sizes, v21.sizes, strict=False):
        rows.append(
            VersionRung(
                corpus_id_v21=old.corpus_id,
                sheets_v21=old.n_sheets,
                corpus_id_v22=new.corpus_id,
                sheets_v22=new.n_sheets,
                acc_contextrag_v21=_acc(v21, old.corpus_id, CTX),
                acc_contextrag_v22=_acc(v22, new.corpus_id, CTX),
                acc_cascade_v21=_acc(v21, old.corpus_id, CASCADE_POLICY),
                acc_cascade_v22=_acc(v22, new.corpus_id, CASCADE_POLICY),
            )
        )
    return rows


def version_claims(v22: LadderReport, v21: LadderReport) -> list[VersionClaim]:
    """Each claim's verdict on both plant versions."""
    old = {c.id: c.verdict for c in v21.claims}
    return [VersionClaim(id=c.id, verdict_v21=old.get(c.id, "absent"), verdict_v22=c.verdict)
            for c in v22.claims]  # fmt: skip


def build_summary(
    report: LadderReport,
    v21: LadderReport,
    *,
    estimate: p2l_money.EstimateRecord | None,
    run_spend: Mapping[str, float],
    p2l_spent_usd: float,
    ledger_line: str,
    program_line: str,
    log_text: str,
) -> P2LSummary:
    """Gather every table of the summary from already-read reports and numbers."""
    return P2LSummary(
        banner=BANNER,
        rungs=rung_lines(report),
        claims=claim_lines(report),
        versions=version_rungs(report, v21),
        version_claims=version_claims(report, v21),
        planned_usd=estimate.planned.total_usd if estimate else None,
        reestimated_usd=estimate.reestimated.total_usd if estimate else None,
        runs=[RunSpend(run=r, spent_usd=usd) for r, usd in sorted(run_spend.items())],
        p2l_spent_usd=p2l_spent_usd,
        p2l_cap_usd=p2l_money.P2L_LEDGER_CAP_USD,
        ledger_line=ledger_line,
        program_line=program_line,
        stage_times=[StageTime(stage=s, hours=h) for s, h in sorted(stage_hours(log_text).items())],
    )


def _run_spend(ladder_runs: Path) -> dict[str, float]:
    folders = sorted(p for p in ladder_runs.glob(f"{P2L_PREFIX}-*") if p.is_dir())
    return {p.name: p2_ledger.spent_usd(p) for p in folders}


def summary_from_root(root: Path, v21_report: Path) -> P2LSummary:
    """The summary of the P2L files under `root`, against EXP-0008's `report.json`."""
    report = LadderReport.model_validate_json(
        (root / "reports" / "p2l" / "ladder" / "report.json").read_text(encoding="utf-8")
    )
    v21 = LadderReport.model_validate_json(v21_report.read_text(encoding="utf-8"))
    estimate_path = root / ESTIMATE_FILE
    estimate = (
        p2l_money.EstimateRecord.model_validate_json(estimate_path.read_text(encoding="utf-8"))
        if estimate_path.is_file()
        else None
    )
    log_path = root / LOG_FILE
    program = ledger.runs_spent_usd(root) + audit_spent_usd(root)
    return build_summary(
        report, v21,
        estimate=estimate,
        run_spend=_run_spend(root / "p2l" / "ladder" / "runs"),
        p2l_spent_usd=p2l_money.p2l_spent_usd(root),
        ledger_line=ledger.summary(root),
        program_line=f"program ${program:.4f} of ${ledger.PROGRAM_CAP_USD:.2f}",
        log_text=log_path.read_text(encoding="utf-8") if log_path.is_file() else "",
    )  # fmt: skip


def write_summary(summary: P2LSummary, out_dir: Path) -> list[Path]:
    """Write `summary.json` and `summary.md` into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "summary.json": summary.model_dump_json(indent=2),
        "summary.md": render_summary(summary),
    }
    for name, text in files.items():
        (out_dir / name).write_text(text + "\n", encoding="utf-8")
    return [out_dir / name for name in files]
