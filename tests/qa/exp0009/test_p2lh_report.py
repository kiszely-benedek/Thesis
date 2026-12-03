"""The P2LH report: pairs, trends, the deadline table, the self-check and the files it writes."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from p2_fixtures import REPO

from plantgraph.qa.exp0001.report_cells import SEED, make_scopes
from plantgraph.qa.exp0001.report_load import CorpusScores
from plantgraph.qa.exp0001.report_models import AG, CTX_HIGH, QuestionScore, SizePoint
from plantgraph.qa.exp0009 import p2lh_render, p2lh_report
from plantgraph.qa.exp0009.p2lh_report import CASCADE_POLICY, P2LHSettings
from plantgraph.qa.models import Outcome

EXP = REPO / "data" / "runs" / "exp0009"
REAL_LADDER = EXP / "p2l" / "ladder"
FAMILY = "LOOKUP_TYPE"
SHEETS = {"H1g22": 2, "H3g22": 4, "H10g22": 10, "H30g22": 30}
needs_real_data = pytest.mark.skipif(
    not (REAL_LADDER / "runs" / "L9-CTXH-H10g22").is_dir(), reason="needs the P2L ladder runs"
)


def _scores(
    right: list[bool], latency: float = 5.0, outcomes: dict[int, Outcome] | None = None
) -> list[QuestionScore]:
    """One score per question; `right` says whether the answer was correct."""
    outcomes = outcomes or {}
    return [
        QuestionScore(
            qid=f"q{i}", family=FAMILY, correct=ok, correct_at_cutoff=ok and latency <= 120,
            cost_usd=0.002, latency_s=latency, outcome=outcomes.get(i, Outcome.ANSWERED),
        )
        for i, ok in enumerate(right)
    ]  # fmt: skip


def _corpus(corpus_id: str, arms: dict[str, list[QuestionScore]]) -> CorpusScores:
    size = SizePoint(
        corpus_id=corpus_id, n_sheets=SHEETS[corpus_id], n_occurrence_nodes=1,
        ctx_prompt_chars=None, ctx_prompt_tokens_median=None, chars_per_token=None,
    )  # fmt: skip
    return CorpusScores(size=size, scores=arms, families=frozenset({FAMILY}))


def _ladder(ctx_right: dict[str, list[bool]]) -> list[CorpusScores]:
    """Agent always right, cascade wrong once, ctx as given (a rung left out has no ctx run)."""
    corpora = []
    for rung in SHEETS:
        arms = {
            AG: _scores([True] * 10),
            CASCADE_POLICY: _scores([True] * 9 + [False]),
        }
        if rung in ctx_right:
            arms[CTX_HIGH] = _scores(ctx_right[rung])
        corpora.append(_corpus(rung, arms))
    return corpora


def test_full_graph_minus_agent_is_paired_per_rung() -> None:
    corpora = _ladder({"H1g22": [True] * 10, "H3g22": [True] * 8 + [False] * 2})
    scopes = make_scopes([c.families for c in corpora])
    deltas = p2lh_report.deltas_of(corpora, scopes, (CTX_HIGH, AG))
    common = {d.corpus_id: d for d in deltas if d.scope == "common"}
    assert set(common) == {"H1g22", "H3g22"}  # H10 and H30 have no full-graph run
    assert common["H1g22"].delta == 0.0 and common["H3g22"].delta == pytest.approx(-0.2)
    assert common["H3g22"].a == CTX_HIGH and common["H3g22"].b == AG and common["H3g22"].n == 10


def test_the_trend_needs_two_rungs_and_names_the_rungs_it_used() -> None:
    corpora = _ladder({"H1g22": [True] * 10})
    scope = make_scopes([c.families for c in corpora])[0]
    assert p2lh_report.trend_of(corpora, scope, (CTX_HIGH, AG)) is None
    more = _ladder(
        {
            "H1g22": [True] * 10,
            "H3g22": [True] * 8 + [False] * 2,
            "H10g22": [True] * 5 + [False] * 5,
        }
    )
    trend = p2lh_report.trend_of(more, scope, (CTX_HIGH, AG))
    assert trend is not None and trend.sizes == ["H1g22", "H3g22", "H10g22"]
    assert trend.slope < 0 and trend.seed == SEED


def test_the_four_rung_trend_uses_the_thirty_sheet_run_when_there_is_one() -> None:
    ctx = {r: [True] * (10 - 3 * i) + [False] * (3 * i) for i, r in enumerate(SHEETS)}
    corpora = _ladder(ctx)
    scope = make_scopes([c.families for c in corpora])[0]
    trend = p2lh_report.trend_of(corpora, scope, (CTX_HIGH, CASCADE_POLICY))
    assert trend is not None and trend.sizes == list(SHEETS)


def test_the_self_check_is_not_run_below_three_rungs_and_fails_on_other_numbers() -> None:
    two = _ladder({"H1g22": [True] * 10, "H3g22": [True] * 10})
    scope = make_scopes([c.families for c in two])[0]
    assert p2lh_report.self_check(two, scope).verdict == "NOT_RUN"
    three = _ladder(
        {"H1g22": [True] * 10, "H3g22": [True] * 9 + [False], "H10g22": [True] * 6 + [False] * 4}
    )
    check = p2lh_report.self_check(three, scope)
    assert (
        check.verdict == "FAIL" and check.found is not None
    )  # synthetic data, not the registered X1
    assert check.expected_slope == -0.2974


def test_the_deadline_table_counts_slow_and_unanswered_questions() -> None:
    scores = _scores([True] * 4, latency=5.0, outcomes={3: Outcome.PARSE_FAILURE})
    slow = [
        s.model_copy(update={"latency_s": lat})
        for s, lat in zip(scores, (5, 130, 310, 5), strict=True)
    ]
    row = p2lh_report.deadline_row("H30g22", CTX_HIGH, slow)
    assert row.slow_120_ids == ["q1", "q2"] and row.slow_300_ids == ["q2"]
    assert row.not_answered == {"q3": "PARSE_FAILURE"} and row.n == 4


def test_a_report_builds_and_the_cascade_comparison_is_kept_apart() -> None:
    corpora = _ladder({"H1g22": [True] * 10, "H3g22": [True] * 9 + [False]})
    report = p2lh_report.build_report(corpora, 120.0)
    assert report.rungs == list(SHEETS)
    assert {d.b for d in report.agent_deltas} == {AG}
    assert {d.b for d in report.cascade_deltas} == {CASCADE_POLICY}
    arms = {c.policy for c in report.cells}
    assert arms == {CTX_HIGH, AG, CASCADE_POLICY}
    assert report.self_check.verdict == "NOT_RUN"


def test_a_report_of_nothing_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one scored rung"):
        p2lh_report.build_report([], 120.0)


def test_the_files_are_written_with_the_figure_columns(tmp_path: Path) -> None:
    report = p2lh_report.build_report(_ladder({"H1g22": [True] * 10}), 120.0)
    paths = p2lh_render.write_files(report, tmp_path, h1000_sheets=921)
    assert [p.name for p in paths] == ["report.md", "report.json", "figure.csv", "figure_marks.csv"]
    with (tmp_path / "figure.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert {"corpus_id", "n_sheets", "arm", "scope", "acc_at_120", "cost_mean"} <= set(rows[0])
    assert {(r["corpus_id"], r["arm"]) for r in rows} >= {("H1g22", CTX_HIGH), ("H30g22", AG)}
    with (tmp_path / "figure_marks.csv").open(encoding="utf-8") as handle:
        marks = {r["mark"]: int(r["sheets"]) for r in csv.DictReader(handle)}
    assert marks == {"context_wall_W": 71, "H1000_does_not_fit": 921}
    assert "Mean $/q x1000" in (tmp_path / "report.md").read_text(encoding="utf-8")
    assert json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["rungs"]


def test_without_a_walls_file_there_is_no_thousand_sheet_mark(tmp_path: Path) -> None:
    report = p2lh_report.build_report(_ladder({}), 120.0)
    p2lh_render.write_files(report, tmp_path, h1000_sheets=None)
    text = (tmp_path / "figure_marks.csv").read_text(encoding="utf-8")
    assert "context_wall_W" in text and "H1000" not in text


def test_the_thirty_sheet_run_is_read_from_p2lh_when_it_exists(tmp_path: Path) -> None:
    p2lh_runs = tmp_path / "p2lh" / "runs"
    (p2lh_runs / "L9-CTXH-H30g22").mkdir(parents=True)
    settings = P2LHSettings(
        ladder_root=REAL_LADDER, p2lh_runs=p2lh_runs, out_dir=tmp_path / "out",
        ctx_policy_dir=EXP / "inputs_p2l",
    )  # fmt: skip
    h30 = p2lh_report.corpus_inputs(settings, "H30g22").run_dirs
    assert h30[CTX_HIGH] == p2lh_runs / "L9-CTXH-H30g22"
    assert h30[AG] == REAL_LADDER / "runs" / "L9-AG-H30g22"
    h10 = p2lh_report.corpus_inputs(settings, "H10g22").run_dirs
    assert h10[CTX_HIGH] == REAL_LADDER / "runs" / "L9-CTXH-H10g22"


def test_a_failed_self_check_still_writes_the_files_and_then_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = {"H1g22": [True] * 10, "H3g22": [True] * 9 + [False], "H10g22": [True] * 6 + [False] * 4}
    monkeypatch.setattr(p2lh_report, "score_rungs", lambda _settings: _ladder(ctx))
    settings = P2LHSettings(
        ladder_root=tmp_path, p2lh_runs=tmp_path, out_dir=tmp_path / "out", ctx_policy_dir=tmp_path
    )
    with pytest.raises(ValueError, match="registered X1"):
        p2lh_report.write_p2lh_report(settings)
    assert (tmp_path / "out" / "report.md").is_file()
    assert "**FAIL**" in (tmp_path / "out" / "report.md").read_text(encoding="utf-8")


@needs_real_data
def test_on_the_real_p2l_data_the_registered_numbers_come_back(tmp_path: Path) -> None:
    """No H30 ContextRAG run yet: the three rungs reproduce X1 and the P2L report's deltas."""
    settings = P2LHSettings(
        ladder_root=REAL_LADDER, p2lh_runs=tmp_path / "none", out_dir=tmp_path,
        ctx_policy_dir=EXP / "inputs_p2l",
    )  # fmt: skip
    report, _ = p2lh_report.write_p2lh_report(settings)
    check = report.self_check
    assert check.verdict == "PASS" and check.found is not None
    assert round(check.found.slope, 4) == -0.2974
    registered = json.loads((EXP / "reports/p2l/ladder/report.json").read_text(encoding="utf-8"))
    wanted = {
        (d["corpus_id"], d["scope"]): (d["n"], d["delta"], d["ci"]["ci_low"], d["ci"]["ci_high"])
        for d in registered["deltas"]
        if d["a"] == CTX_HIGH and d["b"] == CASCADE_POLICY and d["metric"] == "acc@120"
    }
    found = {
        (d.corpus_id, d.scope): (d.n, d.delta, d.ci.ci_low, d.ci.ci_high)
        for d in report.cascade_deltas
    }
    assert found == wanted and len(found) == 6
    assert any("H30g22" in line and "ctx-high" in line for line in report.absent)
