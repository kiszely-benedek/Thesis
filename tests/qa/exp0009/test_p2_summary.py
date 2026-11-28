"""The P2 summary: every table renders from EXP-0008's files standing in for P2's."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from p2_fixtures import EXP0009, REPO

from plantgraph.exp0004.e2e_report_models import E2EReport
from plantgraph.qa.exp0009 import p2_caps, p2_summary
from plantgraph.qa.exp0009.p2_summary_models import DEFERRED_LADDER_LINE, P2Summary
from plantgraph.qa.exp0009.p2_summary_render import render_summary

EXP0008 = REPO / "data" / "runs" / "exp0008"
LOG = """\
=== 2026-11-28T10:00:00Z P2F START P2F
=== 2026-11-28T10:00:30Z P2F START readiness
=== 2026-11-28T10:30:00Z P2F DONE P2F
=== 2026-11-28T11:00:00Z P2D START P2D
=== 2026-11-28T11:30:00Z P2D STOP money
=== 2026-11-28T12:00:00Z P2D START P2D
=== 2026-11-28T13:30:00Z P2D DONE P2D
"""


def _report() -> E2EReport:
    path = EXP0008 / "reports" / "e2e" / "report.json"
    return E2EReport.model_validate_json(path.read_text(encoding="utf-8"))


def _summary(tmp_path: Path) -> P2Summary:
    state = tmp_path / "state"
    p2_caps.raise_ceiling(state, "P2E", 6.0, "guard stop", 8.0, tmp_path / "run_p2.log")
    dirs = [EXP0008 / "p3" / f"H1000g21p{k}V" for k in range(1, 6)]
    return p2_summary.build_p2_summary(
        identity=_report(), v21=_report(), decider_dirs=dirs, ledger_root=tmp_path / "p2",
        step_dirs={"P2D": tmp_path / "p2" / "d", "P2E": tmp_path / "p2" / "e"},
        state_dir=state, log_text=LOG, whole_root=EXP0009, ledger_cap_usd=8.0,
    )  # fmt: skip


def test_stage_hours_pairs_each_done_with_its_latest_start() -> None:
    hours = p2_summary.stage_hours(LOG)
    assert hours == {"P2F": pytest.approx(0.5), "P2D": pytest.approx(1.5)}


def test_every_table_renders_from_exp0008_files(tmp_path: Path) -> None:
    summary = _summary(tmp_path)
    text = render_summary(summary)
    assert [a.label for a in summary.arms] == ["R5", "V-d0", "V-d2", "V-d4"]
    assert [c.claim for c in summary.claims][0] == "E1"
    assert len(summary.corpora) == 5 and len(summary.d4) == 5
    assert {d.decider for d in summary.deciders} == {"d0", "d1", "d2", "d4"}
    assert summary.raises[0].to_usd == 6.0 and "guard stop" in text
    for heading in ("## 1.", "## 2.", "## 3.", "## 4."):
        assert heading in text
    assert summary.versions[0].difference == 0.0  # the same report on both sides


def test_the_deferred_ladder_line_and_the_banner_are_present(tmp_path: Path) -> None:
    text = render_summary(_summary(tmp_path))
    assert DEFERRED_LADDER_LINE == "X1/X2: not run in this stage (deferred to P2L)"
    assert DEFERRED_LADDER_LINE in text
    assert "R5:" in text and "R8:" in text


def _json_numbers(node: object, found: list[float]) -> None:
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        found.append(float(node))
    elif isinstance(node, dict):
        for value in node.values():
            _json_numbers(value, found)
    elif isinstance(node, list):
        for value in node:
            _json_numbers(value, found)


def _decimals(token: str) -> int:
    return len(token.partition(".")[2])


def test_every_number_of_the_markdown_is_in_the_json(tmp_path: Path) -> None:
    summary = _summary(tmp_path)
    document = json.loads(summary.model_dump_json())
    numbers: list[float] = []
    _json_numbers(document, numbers)
    strings = json.dumps(document)
    # the banner and the whole-root ledger line are text in the JSON as well; skip their prose
    body = render_summary(summary).replace(summary.banner, "")
    body = body.replace(summary.whole_root_ledger_line, "")
    for token in re.findall(r"(?<![\w.])-?\d+\.\d+(?![\w.])", body):
        places = _decimals(token)
        in_numbers = any(f"{n:.{places}f}" == token for n in numbers)
        in_ratio = any(  # a share printed as correct/n is computed from two JSON integers
            f"{c / n:.{places}f}" == token
            for c in numbers
            for n in numbers
            if n and float(c).is_integer() and float(n).is_integer() and c <= n
        )
        assert in_numbers or in_ratio or token in strings, token
