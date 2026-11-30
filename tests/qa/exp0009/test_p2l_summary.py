"""The P2L summary: every table renders from EXP-0008's ladder report standing in for P2L's."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from p2_fixtures import REPO

from plantgraph.qa.exp0001.report_models import LadderReport
from plantgraph.qa.exp0009 import launcher_p2l, p2l_summary
from plantgraph.qa.exp0009.p2l_summary_models import P2LSummary
from plantgraph.qa.exp0009.p2l_summary_render import render_summary

REPORT = REPO / "data" / "runs" / "exp0008" / "reports" / "ladder" / "report.json"
LOG = """\
=== 2026-11-30T10:00:00Z P2LC START P2LC
=== 2026-11-30T11:30:00Z P2LC DONE P2LC
"""
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
#: a number standing alone, not a digit inside an id (EXP-0009, H1g22, v2.1, acc@120)
STANDALONE = re.compile(r"(?<![\w.@-])-?\d+(?:\.\d+)?(?![\w])")


def _report() -> LadderReport:
    return LadderReport.model_validate_json(REPORT.read_text(encoding="utf-8"))


def _summary(run_spend: dict[str, float] | None = None) -> P2LSummary:
    return p2l_summary.build_summary(
        _report(), _report(), estimate=None, run_spend=run_spend or {"L9-AG-H1g22": 0.0123},
        p2l_spent_usd=0.0123, ledger_line="runs $1.0000 of $30 (left $29.0000)",
        program_line="program $1.0000 of $40.00", log_text=LOG,
    )  # fmt: skip


def _json_numbers(text: str) -> list[float]:
    """Every number in the JSON, as a value and inside strings."""
    return [float(token) for token in NUMBER.findall(text.replace(",", ""))]


def test_every_table_renders() -> None:
    markdown = render_summary(_summary())
    for heading in ("## 1. The rungs", "## 2. The claims", "## 3. v2.1", "## 4. Money",
                    "## 5. Machine time"):  # fmt: skip
        assert heading in markdown
    assert "n/a" in markdown  # ContextRAG has no run at the 32-sheet rung
    assert "L9-AG-H1g22" in markdown and "P2LC" in markdown


def test_every_number_in_the_markdown_is_in_the_json() -> None:
    summary = _summary()
    values = _json_numbers(summary.model_dump_json())
    for token in STANDALONE.findall(render_summary(summary).replace(",", "")):
        digits = len(token.partition(".")[2])
        assert any(round(v, digits) == pytest.approx(float(token)) for v in values), token


def test_each_rung_id_is_mapped_to_its_realized_sheets() -> None:
    summary = _summary()
    assert {r.corpus_id: r.sheets for r in summary.rungs} == {
        "H1g21": 1, "H3g21": 3, "H10g21": 11, "H30g21": 32,
    }  # fmt: skip
    x4 = next(c for c in summary.claims if c.id == "X4").value
    assert "H10g21 (11 sheets)" in x4  # EXP-0008's own X4 text names the nominal rung
    assert [c.id for c in summary.claims] == ["X1", "X2", "X3", "X4", "X5", "X6"]
    assert summary.claims[5].verdict == "NOT_RUN"


def test_the_rung_numbers_come_from_the_report() -> None:
    rung = _summary().rungs[0]
    assert rung.acc_contextrag == pytest.approx(0.7794117647)
    assert rung.cost_ratio == pytest.approx(3.22, abs=0.005)  # X4's printed ratio at H1g21
    assert _summary().rungs[3].acc_contextrag is None  # no ContextRAG run at 32 sheets


def test_the_v21_comparison_lists_every_claim() -> None:
    summary = _summary()
    assert len(summary.versions) == 4
    assert all(v.verdict_v21 == v.verdict_v22 for v in summary.version_claims)


def test_the_summary_command_reads_files_and_writes_both_outputs(tmp_path: Path) -> None:
    ladder = tmp_path / "reports" / "p2l" / "ladder"
    ladder.mkdir(parents=True)
    (ladder / "report.json").write_text(REPORT.read_text(encoding="utf-8"), encoding="utf-8")
    code = launcher_p2l.main(["p2l-summary", "--root", str(tmp_path), "--v21-report", str(REPORT)])
    assert code == 0
    out = tmp_path / "reports" / "p2l"
    summary = P2LSummary.model_validate_json((out / "summary.json").read_text(encoding="utf-8"))
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["rungs"]
    assert "## 1. The rungs" in (out / "summary.md").read_text(encoding="utf-8")
    assert summary.planned_usd is None and summary.runs == []
