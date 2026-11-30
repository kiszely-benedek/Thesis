"""P2L money: keys, estimate, the $4.03 ledger, run caps, the guard and the money commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plantgraph.qa.exp0001.prompt_size import PROMPT_FRAME_CHARS, size_from_counts
from plantgraph.qa.exp0008.ledger import LedgerExhausted
from plantgraph.qa.exp0009 import launcher_p2l, p2l_money, p2l_plan

QUESTIONS = {"H1g22": 58, "H3g22": 66, "H10g22": 74, "H30g22": 76}
SHEETS = {"H1g22": 2, "H3g22": 4, "H10g22": 10, "H30g22": 30}
CTX_RUNGS = ("H1g22", "H3g22", "H10g22")


def _plan() -> p2l_plan.P2LPlan:
    """The four rungs of the design, written by hand (no planning, so the test is fast)."""
    rungs = tuple(
        p2l_plan.LadderRung22(
            corpus_id=rung_id, nominal_sheets=nominal, seed=1, rule="fewest_units_reaching",
            n_units=1, predicted_sheets=SHEETS[rung_id], predicted_process_sheets=1,
            document_untagged=(True,), contextrag=nominal <= 10,
        )
        for rung_id, nominal in zip(SHEETS, (1, 3, 10, 30), strict=True)
    )  # fmt: skip
    return p2l_plan.P2LPlan(
        rungs=rungs, h1_candidates_tried=(1,), wall_plants=("H100g22p1", "H1000g22p1"),
        seeds_sha256="0" * 64, plan_sha256="0" * 64,
    )  # fmt: skip


def _paid(path: Path, usd: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"response": {"from_cache": False, "cost_usd": usd}}
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")


def test_the_keys_and_the_cap_are_the_design_figures() -> None:
    keys = p2l_money.COST_KEYS_USD
    assert keys["cyp-H1g22"] == 0.000517 and keys["cyp-H30g22"] == 0.000651
    assert keys["ag-H3g22"] == 0.000627 and keys["ag-H30g22"] == 0.001495
    assert [keys[f"ctx-{r}"] for r in CTX_RUNGS] == [0.004588, 0.008574, 0.020097]
    assert len(keys) == 11 and "ctx-H30g22" not in keys
    assert p2l_money.P2L_LEDGER_CAP_USD == 4.03


def test_the_estimate_is_the_design_figure() -> None:
    estimate = p2l_money.estimate(_plan(), QUESTIONS)
    assert estimate.cascade_usd == 0.4199 and estimate.contextrag_usd == 2.3192
    assert estimate.total_usd == 2.7391


def test_the_own_caps_sum_to_one_and_a_half_times_the_estimate() -> None:
    total = p2l_money.own_caps_total_usd(_plan(), QUESTIONS)
    # each run's cap is rounded up to 0.0001, so the sum is a hair above 1.5 x $2.73905 = $4.1086
    assert total == pytest.approx(4.1091, abs=1e-9)
    assert total == pytest.approx(1.5 * 2.73905, abs=1e-3)


def test_contextrag_has_no_key_on_the_thirty_sheet_rung() -> None:
    with pytest.raises(ValueError, match="ctx-H30g22"):
        p2l_money.cost_key("ctx", "H30g22")


def test_the_reestimate_rescales_contextrag_by_real_over_predicted_chars() -> None:
    plan = _plan()
    predicted = {r: p2l_money.predicted_prompt_chars(SHEETS[r]) for r in CTX_RUNGS}
    same = p2l_money.estimate(plan, QUESTIONS, predicted)
    assert same == p2l_money.estimate(plan, QUESTIONS)
    doubled = p2l_money.estimate(plan, QUESTIONS, {r: 2 * c for r, c in predicted.items()})
    assert doubled.contextrag_usd == pytest.approx(2 * same.contextrag_usd, abs=2e-4)
    assert doubled.cascade_usd == same.cascade_usd


def test_the_reestimate_names_a_missing_input() -> None:
    with pytest.raises(ValueError, match="H30g22"):
        p2l_money.estimate(_plan(), {"H1g22": 1, "H3g22": 1, "H10g22": 1})
    with pytest.raises(ValueError, match="prompt size"):
        p2l_money.estimate(_plan(), QUESTIONS, {"H1g22": 1})


def test_the_gate_fails_above_the_ledger() -> None:
    p2l_money.require_within_ledger(4.03)
    with pytest.raises(LedgerExhausted, match="4.0301"):
        p2l_money.require_within_ledger(4.0301)


def test_the_run_cap_is_its_own_cap_when_both_ledgers_have_room(tmp_path: Path) -> None:
    assert p2l_money.run_cap_usd(0.1, tmp_path) == pytest.approx(0.1)


def test_the_run_cap_is_cut_to_the_p2l_ledger_left(tmp_path: Path) -> None:
    _paid(tmp_path / "p2l" / "ladder" / "runs" / "a" / "calls.jsonl", 3.95)
    assert p2l_money.run_cap_usd(0.5, tmp_path) == pytest.approx(0.08)


def test_the_run_cap_is_cut_to_the_root_runs_ledger_left(tmp_path: Path) -> None:
    _paid(tmp_path / "p1c" / "runs" / "S9" / "calls.jsonl", 26.80)  # P1's money: root $0.07 left
    assert p2l_money.p2l_left_usd(tmp_path) == pytest.approx(4.03)
    assert p2l_money.run_cap_usd(0.5, tmp_path) == pytest.approx(0.07)


def test_an_exhausted_ledger_refuses_a_run(tmp_path: Path) -> None:
    _paid(tmp_path / "p2l" / "run" / "calls.jsonl", 4.03)
    with pytest.raises(LedgerExhausted, match="P2L ledger"):
        p2l_money.run_cap_usd(0.1, tmp_path)
    other = tmp_path / "other"
    _paid(other / "p1c" / "calls.jsonl", 26.87)
    with pytest.raises(LedgerExhausted, match="runs ledger"):
        p2l_money.run_cap_usd(0.1, other)


def test_a_resumed_run_adds_what_it_already_spent(tmp_path: Path) -> None:
    run = tmp_path / "p2l" / "ladder" / "runs" / "L9-AG-H1g22"
    _paid(run / "calls.jsonl", 0.30)
    # the ledger left is 4.03 - 0.30; the cap asked for is below that, so the run gets 0.30 + 0.2
    assert p2l_money.resumed_run_cap_usd(0.2, tmp_path, run) == pytest.approx(0.5)


def test_the_ledger_counts_p2l_calls_only(tmp_path: Path) -> None:
    _paid(tmp_path / "p2l" / "ladder" / "runs" / "r" / "calls.jsonl", 1.0)
    _paid(tmp_path / "p2l" / "reports" / "copy" / "calls.jsonl", 9.0)  # a copy, not new spend
    _paid(tmp_path / "p2" / "identity" / "calls.jsonl", 5.0)
    _paid(tmp_path / "p1c" / "runs" / "calls.jsonl", 7.0)
    assert p2l_money.p2l_spent_usd(tmp_path) == pytest.approx(1.0)


def test_the_projection_scales_the_reference_cost_per_question_by_prompt_chars() -> None:
    # H3: $0.5 over 66 questions at 155,387 chars; H10: 74 questions at 385,337 chars
    projected = p2l_money.project_ctx_usd(74, 0.5, 66, 385_337, 155_387)
    assert projected == pytest.approx(74 * (0.5 / 66) * (385_337 / 155_387), rel=1e-6)


def test_the_guard_passes_under_the_money_left_and_stops_over_it(tmp_path: Path) -> None:
    _paid(tmp_path / "p2l" / "ladder" / "runs" / "a" / "calls.jsonl", 1.0)  # left 3.03
    assert p2l_money.check_ctx_projection(3.0, tmp_path) == pytest.approx(3.03)
    with pytest.raises(LedgerExhausted, match="projected"):
        p2l_money.check_ctx_projection(3.04, tmp_path)


# ---- the commands, on a tmp root --------------------------------------------------------------


def _ladder_root(tmp_path: Path) -> Path:
    """A root with the plan, the question files and the prompt sizes of the design's example."""
    root = tmp_path / "exp"
    (root / "prereg").mkdir(parents=True)
    p2l_plan.write_p2l_plan(root / "prereg" / "plan_p2l.json", _plan())
    ladder = root / "p2l" / "ladder"
    for rung_id, n in QUESTIONS.items():
        path = ladder / "questions" / rung_id / "questions.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text("{}\n" * n, encoding="utf-8")
    context = {
        r: p2l_money.predicted_prompt_chars(s) - PROMPT_FRAME_CHARS for r, s in SHEETS.items()
    }
    rows = [size_from_counts(r, SHEETS[r], 1, context[r]) for r in SHEETS]
    sizes = [row.model_dump(mode="json") for row in rows]
    (ladder / "prompt_size.json").write_text(json.dumps(sizes), encoding="utf-8")
    return root


def _run(*argv: str) -> int:
    return launcher_p2l.main(list(argv))


def test_the_run_cap_command_prints_the_cap_and_the_resume_adds_the_spend(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    argv = ["run-cap", "--root", str(root), "--rung", "H3g22", "--arm", "ctx"]
    assert _run(*argv) == 0
    assert float(capsys.readouterr().out) == pytest.approx(66 * 0.008574 * 1.5, abs=1e-4)
    run = root / "p2l" / "ladder" / "runs" / "L9-CTXH-H3g22"
    _paid(run / "calls.jsonl", 0.2)
    assert _run(*argv, "--run-dir", str(run)) == 0
    assert float(capsys.readouterr().out) == pytest.approx(0.2 + 66 * 0.008574 * 1.5, abs=1e-4)


def test_the_run_cap_command_refuses_contextrag_at_thirty_sheets(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    assert _run("run-cap", "--root", str(root), "--rung", "H30g22", "--arm", "ctx") == 1
    assert "ctx-H30g22" in capsys.readouterr().err


def test_the_estimate_command_writes_the_record_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    assert _run("estimate", "--root", str(root)) == 0
    assert "re-estimate $2.7391" in capsys.readouterr().out
    text = (root / "p2l" / "estimate.json").read_text(encoding="utf-8")
    record = p2l_money.EstimateRecord.model_validate_json(text)
    assert record.question_counts == QUESTIONS and record.reestimated.total_usd == 2.7391
    assert _run("estimate", "--root", str(root)) == 1  # never overwritten


def test_the_estimate_command_stops_and_writes_nothing_above_the_ledger(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    for rung_id in ("H3g22", "H10g22"):  # triple the dearest runs' questions
        path = root / "p2l" / "ladder" / "questions" / rung_id / "questions.jsonl"
        path.write_text("{}\n" * (3 * QUESTIONS[rung_id]), encoding="utf-8")
    assert _run("estimate", "--root", str(root)) == 1
    assert "at most $4.03" in capsys.readouterr().err
    assert not (root / "p2l" / "estimate.json").exists()


def test_the_project_ctx_command_passes_under_the_money_left_and_stops_over_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    calls = root / "p2l" / "ladder" / "runs" / "L9-CTXH-H3g22" / "calls.jsonl"
    _paid(calls, 0.5)  # H10 projects to about 74 x (0.5 / 66) x 2.48 = $1.39
    assert _run("project-ctx", "--root", str(root)) == 0
    assert "projected $1.3" in capsys.readouterr().out
    _paid(calls, 2.5)  # H10 projects to about $6.9, over the money left
    assert _run("project-ctx", "--root", str(root)) == 1
    assert "projected" in capsys.readouterr().err


def test_the_spent_command_prints_the_three_ledgers(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _paid(tmp_path / "p2l" / "run" / "calls.jsonl", 1.0)
    assert _run("spent", "--root", str(tmp_path)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("P2L $1.0000 of $4.03")
    assert lines[1].startswith("runs $1.0000 of $26.87")
    assert lines[2] == "program $1.0000 of $35.00"
