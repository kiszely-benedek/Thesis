"""Write the P2LH report as markdown, JSON and the figure's CSV files (design section 4).

The figure CSVs keep the column layout of the frozen EXP-0001 report, so `p2lh_figure.py` reads them
with the same reader as `p2l_figure.py`.
"""

from __future__ import annotations

import csv
from pathlib import Path

from plantgraph.qa.exp0001.ladder_stats import log10_sheets
from plantgraph.qa.exp0001.report_models import ArmCell, PairedDelta, Trend
from plantgraph.qa.exp0001.report_render import FIGURE_COLUMNS
from plantgraph.qa.exp0009.p2lh_models import DeadlineRow, P2LHReport, SelfCheck
from plantgraph.qa.exp0009.p2lh_money import WINDOW_WALL_SHEETS

TITLE = "EXP-0009 P2LH: the full graph against the agent and the cascade (exploratory)"
FULL_GRAPH = "ctx-high"
MILLI = 1000.0  # costs are shown in thousandths of a dollar per question


def write_files(report: P2LHReport, out_dir: Path, h1000_sheets: int | None) -> list[Path]:
    """Write `report.md`, `report.json`, `figure.csv` and `figure_marks.csv` into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    texts = {"report.md": render_markdown(report), "report.json": report.model_dump_json(indent=2)}
    for name, text in texts.items():
        (out_dir / name).write_text(text + "\n", encoding="utf-8")
    sheets = {s.corpus_id: s.n_sheets for s in report.sizes}
    figure = _write_figure(report.cells, sheets, out_dir / "figure.csv")
    marks = _write_marks(out_dir / "figure_marks.csv", h1000_sheets)
    return [out_dir / "report.md", out_dir / "report.json", figure, marks]


def _write_figure(cells: list[ArmCell], sheets: dict[str, int], path: Path) -> Path:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIGURE_COLUMNS)
        for c in cells:
            n_sheets, acc = sheets[c.corpus_id], c.acc_at_120
            head = [c.corpus_id, n_sheets, f"{log10_sheets(n_sheets):.4f}", c.policy, c.scope, c.n]
            writer.writerow(
                [*head, acc.estimate, acc.ci_low, acc.ci_high, c.cost_mean, c.latency_median]
            )
    return path


def _write_marks(path: Path, h1000_sheets: int | None) -> Path:
    """The vertical marks: the context wall W, and the 1000-sheet plant when its size is known."""
    marks = {"context_wall_W": WINDOW_WALL_SHEETS}
    if h1000_sheets is not None:
        marks["H1000_does_not_fit"] = h1000_sheets
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["mark", "sheets", "log10_sheets"])
        for name, sheets in marks.items():
            writer.writerow([name, sheets, f"{log10_sheets(sheets):.4f}"])
    return path


# ---- markdown -----------------------------------------------------------------------------------


def render_markdown(report: P2LHReport) -> str:
    """The whole report as one markdown document."""
    parts = [
        f"# {TITLE}",
        f"Cutoff {report.cutoff_s:g} s (acc@{report.cutoff_s:g}); paired bootstrap {report.n_boot} "
        f"resamples, seed {report.seed}, 95 % percentile CI. Rungs: {', '.join(report.rungs)}.",
        "## Self-check against the registered X1",
        _self_check_text(report.self_check),
        "## Arms per rung",
        _cells_table(report.cells),
        "## Full graph - agent",
        _deltas_table(report.agent_deltas),
        _trend_text(report.agent_trend),
        "## Full graph - cascade (kept apart from the agent comparison)",
        _deltas_table(report.cascade_deltas),
        _trend_text(report.cascade_trend),
        "## Deadlines and outcomes (all families)",
        _deadline_table(report.deadlines),
        _deadline_ids(report.deadlines),
        "## Scopes",
        _scopes_text(report),
        "## Arms or rungs not scored",
        "\n".join(f"- {line}" for line in report.absent) or "none",
    ]
    return "\n\n".join(parts)


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def _self_check_text(check: SelfCheck) -> str:
    expected = (
        f"{check.expected_slope:+.4f} [{check.expected_ci_low:+.4f}, {check.expected_ci_high:+.4f}]"
    )
    if check.found is None:
        return (
            f"**{check.verdict}**: registered {expected}; the three P2L rungs were not all scored."
        )
    found = check.found
    measured = f"{found.slope:+.4f} [{found.ci.ci_low:+.4f}, {found.ci.ci_high:+.4f}]"
    rungs = ", ".join(found.sizes)
    return f"**{check.verdict}**: registered {expected}, recomputed over {rungs}: {measured}."


def _cells_table(cells: list[ArmCell]) -> str:
    header = ["Rung", "Arm", "Scope", "n", "acc@cutoff [95% CI]", "Uncut", "Mean $/q x1000"]
    header += ["Median $/q x1000"]
    return _table(header, [_cell_row(c) for c in cells])


def _cell_row(c: ArmCell) -> list[str]:
    acc = c.acc_at_120
    return [
        c.corpus_id, c.policy, c.scope, str(c.n),
        f"{acc.estimate:.3f} [{acc.ci_low:.3f}, {acc.ci_high:.3f}]", f"{c.acc_uncut:.3f}",
        f"{c.cost_mean * MILLI:.3f}", f"{c.cost_median * MILLI:.3f}",
    ]  # fmt: skip


def _deltas_table(deltas: list[PairedDelta]) -> str:
    header = ["Rung", "Scope", "Difference", "n", "Delta", "95% CI"]
    rows = [
        [d.corpus_id, d.scope, f"{d.a} - {d.b}", str(d.n), f"{d.delta:+.5f}",
         f"[{d.ci.ci_low:+.5f}, {d.ci.ci_high:+.5f}]"]
        for d in deltas
    ]  # fmt: skip
    return _table(header, rows)


def _trend_text(trend: Trend | None) -> str:
    if trend is None:
        return "Trend over log10(sheets): not computed (fewer than two rungs have both arms)."
    return (
        f"Trend over log10(sheets), common families, {', '.join(trend.sizes)}: slope "
        f"{trend.slope:+.4f} per log10(sheets), "
        f"95% CI [{trend.ci.ci_low:+.4f}, {trend.ci.ci_high:+.4f}]."
    )


def _deadline_table(rows: list[DeadlineRow]) -> str:
    header = ["Rung", "Arm", "n", "> 120 s", "> 300 s", "Not ANSWERED"]
    body = [
        [r.corpus_id, r.arm, str(r.n), str(len(r.slow_120_ids)), str(len(r.slow_300_ids)),
         str(len(r.not_answered))]
        for r in rows
    ]  # fmt: skip
    return _table(header, body)


def _deadline_ids(rows: list[DeadlineRow]) -> str:
    """The question ids behind the full graph's counts, which a reader will ask about."""
    lines = []
    for r in (r for r in rows if r.arm == FULL_GRAPH):
        outcomes = ", ".join(f"{q} ({o})" for q, o in r.not_answered.items()) or "none"
        lines.append(
            f"- **{r.corpus_id} {r.arm}**: over 120 s: {', '.join(r.slow_120_ids) or 'none'}; "
            f"over 300 s: {', '.join(r.slow_300_ids) or 'none'}; not answered: {outcomes}"
        )
    return "\n".join(lines)


def _scopes_text(report: P2LHReport) -> str:
    return "\n".join(
        f"- **{name}** ({len(families)} families): {', '.join(families)}"
        for name, families in report.scope_families.items()
    )
