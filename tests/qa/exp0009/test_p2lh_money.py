"""P2LH money: the price above the step, the cost key, the estimate, the ledger and the CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plantgraph.qa.exp0001.prompt_size import PromptSize
from plantgraph.qa.exp0008.ledger import LedgerExhausted
from plantgraph.qa.exp0009 import launcher_p2lh, p2lh_money

REF_COMPLETIONS = [1000, 1560]  # mean 1,280: the figure measured on L9-CTXH-H10g22


def _size(sheets: int = 30, tokens: int = 353_450, fits: bool = True) -> PromptSize:
    return PromptSize(
        corpus_id="H30g22", sheets=sheets, occurrence_nodes=2200, context_chars=895_000,
        prompt_chars=897_231, chars_per_sheet=29_900, chars_per_node=407.0,
        est_prompt_tokens=tokens, above_price_step=True, fits_window=fits, seconds=1.0,
    )  # fmt: skip


def _paid(path: Path, usd: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"response": {"from_cache": False, "cost_usd": usd}}
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")


def _root(tmp_path: Path, n_questions: int = 76) -> Path:
    """A root with the three P2L inputs the estimate reads."""
    ladder = tmp_path / "p2l" / "ladder"
    ladder.mkdir(parents=True)
    (ladder / "prompt_size.json").write_text(f"[{_size().model_dump_json()}]", encoding="utf-8")
    questions = ladder / "questions" / "H30g22"
    questions.mkdir(parents=True)
    (questions / "questions.jsonl").write_text("{}\n" * n_questions, encoding="utf-8")
    run = ladder / "runs" / p2lh_money.REFERENCE_RUN
    run.mkdir(parents=True)
    rows = [json.dumps({"completion_tokens": c}) for c in REF_COMPLETIONS]
    (run / "answers.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return tmp_path


def test_the_constants_are_the_design_figures() -> None:
    assert p2lh_money.PROMPT_USD_PER_M_ABOVE_STEP == 0.25
    assert p2lh_money.COMPLETION_USD_PER_M_ABOVE_STEP == 0.75
    assert p2lh_money.P2LH_LEDGER_CAP_USD == 8.25
    assert p2lh_money.CAP_MULTIPLIER == 1.2 and p2lh_money.WINDOW_WALL_SHEETS == 71


def test_the_cost_key_is_the_design_figure() -> None:
    key = p2lh_money.cost_key_usd(353_450, 2 * 1_280)
    assert key == pytest.approx(0.0902825, abs=1e-9)  # (353450 x 0.25 + 2560 x 0.75) / 1e6


def test_the_cap_rounds_up_to_five_cents_and_not_past_float_noise() -> None:
    assert p2lh_money.own_cap_usd(76, 0.0902825) == 8.25  # 1.2 x 76 x key = 8.2339
    assert p2lh_money.own_cap_usd(1, 0.125) == 0.15  # exactly 1.2 x 0.125, not 0.20
    assert p2lh_money.own_cap_usd(1, 0.1251) == 0.2


def test_a_prompt_outside_the_window_or_at_the_wall_is_refused() -> None:
    assert p2lh_money.window_problems(_size()) == []
    assert "window" in p2lh_money.window_problems(_size(fits=False))[0]
    assert "wall" in p2lh_money.window_problems(_size(sheets=71))[0]
    with pytest.raises(ValueError, match="wall W = 71"):
        p2lh_money.build_estimate(_size(sheets=71), 76, 1_280)
    assert p2lh_money.window_problems(_size(sheets=70)) == []


def test_the_estimate_from_the_files_is_the_design_figure(tmp_path: Path) -> None:
    estimate = p2lh_money.estimate_from_files(_root(tmp_path))
    assert (estimate.n_questions, estimate.prompt_tokens) == (76, 353_450)
    assert estimate.completion_tokens == 2_560
    assert estimate.cost_key_usd == 0.090283
    assert estimate.estimate_usd == 6.8615
    assert estimate.own_cap_usd == 8.25


def test_a_missing_reference_run_is_named(tmp_path: Path) -> None:
    root = _root(tmp_path)
    (root / "p2l/ladder/runs" / p2lh_money.REFERENCE_RUN / "answers.jsonl").unlink()
    with pytest.raises(FileNotFoundError, match="answers.jsonl"):
        p2lh_money.estimate_from_files(root)


def test_the_run_cap_is_cut_to_the_ledger_left(tmp_path: Path) -> None:
    assert p2lh_money.run_cap_usd(8.25, tmp_path) == 8.25
    _paid(tmp_path / "p2lh" / "runs" / "R" / "calls.jsonl", 3.0)
    assert p2lh_money.p2lh_spent_usd(tmp_path) == 3.0
    assert p2lh_money.run_cap_usd(8.25, tmp_path) == 5.25
    _paid(tmp_path / "p2lh" / "runs" / "R2" / "calls.jsonl", 5.25)
    with pytest.raises(LedgerExhausted, match="8.25"):
        p2lh_money.run_cap_usd(8.25, tmp_path)


def test_a_resume_adds_what_the_run_already_spent(tmp_path: Path) -> None:
    run = tmp_path / "p2lh" / "runs" / "L9-CTXH-H30g22"
    _paid(run / "calls.jsonl", 2.0)
    assert p2lh_money.resumed_run_cap_usd(8.25, tmp_path, run) == 8.25  # 2.0 + (8.25 - 2.0)
    assert p2lh_money.resumed_run_cap_usd(8.25, tmp_path, tmp_path / "none") == 6.25


def test_the_program_total_is_given_with_and_without_p2lh(tmp_path: Path) -> None:
    _paid(tmp_path / "p2l" / "runs" / "A" / "calls.jsonl", 1.0)
    _paid(tmp_path / "p2lh" / "runs" / "B" / "calls.jsonl", 2.0)
    assert p2lh_money.program_totals_usd(tmp_path) == (3.0, 1.0)


def test_the_cli_prints_the_estimate_and_writes_it_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _root(tmp_path)
    assert launcher_p2lh.main(["estimate", "--root", str(root), "--write"]) == 0
    assert "estimate $6.8615, own cap $8.25" in capsys.readouterr().out
    written = root / "p2lh" / "estimate.json"
    assert json.loads(written.read_text(encoding="utf-8"))["cost_key_usd"] == 0.090283
    assert launcher_p2lh.main(["estimate", "--root", str(root), "--write"]) == 0  # same content
    written.write_text("{}", encoding="utf-8")
    assert launcher_p2lh.main(["estimate", "--root", str(root), "--write"]) == 1
    assert "written once" in capsys.readouterr().err


def test_the_cli_commands_print_the_key_the_cap_and_the_ledger(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_root(tmp_path))
    assert launcher_p2lh.main(["cost-key", "--root", root]) == 0
    assert launcher_p2lh.main(["run-cap", "--root", root]) == 0
    assert launcher_p2lh.main(["spent", "--root", root]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ["0.090283", "8.25"]
    assert lines[2] == "P2LH $0.0000 of $8.25 (left $8.2500)"
    assert "without it" in lines[3]


def test_the_cli_reports_a_failure_as_an_error_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert launcher_p2lh.main(["cost-key", "--root", str(tmp_path)]) == 1
    assert capsys.readouterr().err.startswith("ERROR: ")
