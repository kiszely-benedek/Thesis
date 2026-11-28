"""P2 money: keys, ceilings, the $8 cap, the ledger, the ceiling raise and the E2E guard."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plantgraph.qa.exp0008.ledger import LedgerExhausted
from plantgraph.qa.exp0009 import launcher_p2, p2_caps, p2_ledger


def _paid(path: Path, usd: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"response": {"from_cache": False, "cost_usd": usd}}
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")


def test_keys_ceilings_and_cap_are_the_design_figures() -> None:
    assert p2_caps.P2_COST_PER_QUESTION_USD == {"cyp": 0.000631, "ag": 0.001434}
    assert p2_caps.P2_STEP_CEILING_USD == {"P2D": 0.50, "P2E": 4.71}
    assert p2_ledger.P2_LEDGER_CAP_USD == 8.00
    assert sum(p2_caps.P2_STEP_CEILING_USD.values()) <= p2_ledger.P2_LEDGER_CAP_USD


def test_estimates_are_the_design_figures() -> None:
    assert p2_caps.p2e_estimate_usd() == 3.14
    assert p2_caps.P2D_ESTIMATE_USD == 0.28


def test_run_cap_has_the_factor_and_the_five_question_floor() -> None:
    assert p2_caps.run_cap(235, "cyp") == pytest.approx(0.2224, abs=1.5e-4)  # 0.22243 rounded up
    assert p2_caps.run_cap(235, "ag") == pytest.approx(0.5055, abs=1e-4)
    # below five questions the reservation of five applies; at these keys that is the 0.01 minimum
    assert p2_caps.run_cap(1, "ag") == p2_caps.run_cap(3, "ag") == 0.01
    with pytest.raises(ValueError, match="tier"):
        p2_caps.run_cap(10, "ctx")


def test_d4_cap_is_one_and_a_half_times_candidates_times_the_call_price() -> None:
    assert p2_caps.d4_own_cap(2453) == round(1.5 * 2453 * 0.000171, 4)


def test_cap_is_cut_to_the_step_ceiling_and_the_ledger_left(tmp_path: Path) -> None:
    ledger_root, step = tmp_path / "p2", tmp_path / "p2" / "e2e"
    _paid(step / "a" / "calls.jsonl", 4.50)
    # the step has $0.21 left of 4.71; the ledger has $3.50 left
    assert p2_ledger.run_cap_usd(0.5, ledger_root, step, 4.71, 8.0) == pytest.approx(0.21)
    assert p2_ledger.run_cap_usd(0.1, ledger_root, step, 4.71, 8.0) == pytest.approx(0.1)
    with pytest.raises(LedgerExhausted, match="step ceiling"):
        p2_ledger.run_cap_usd(0.1, ledger_root, step, 4.50, 8.0)
    with pytest.raises(LedgerExhausted, match="ledger"):
        p2_ledger.run_cap_usd(0.1, ledger_root, step, 9.0, 4.5)


def test_a_resumed_run_adds_what_it_already_spent(tmp_path: Path) -> None:
    ledger_root, step = tmp_path / "p2", tmp_path / "p2" / "e2e"
    run = step / "arm" / "run"
    _paid(run / "calls.jsonl", 0.30)
    capped = p2_ledger.resumed_run_cap_usd(0.2, ledger_root, step, 4.71, 8.0, run)
    assert capped == pytest.approx(0.30 + 0.2)


def test_the_ledger_counts_p2_calls_and_d4_and_skips_copies(tmp_path: Path) -> None:
    root = tmp_path
    _paid(root / "p2" / "identity" / "e2e" / "d0" / "live" / "runs" / "r" / "calls.jsonl", 1.0)
    _paid(root / "p2" / "identity" / "deciders" / "V" / "decisions" / "d4_llm_calls.jsonl", 0.25)
    _paid(root / "p2" / "reports" / "copy" / "calls.jsonl", 9.0)  # a byte copy, not new spend
    _paid(root / "p1c" / "runs" / "S9" / "calls.jsonl", 5.0)  # P1's money
    _paid(root / "p2l" / "runs" / "L9" / "calls.jsonl", 3.0)  # the later ladder's money
    assert p2_ledger.spent_usd(root / "p2") == pytest.approx(1.25)


def test_two_ledgers_with_their_own_root_and_cap_are_independent(tmp_path: Path) -> None:
    _paid(tmp_path / "p2" / "run" / "calls.jsonl", 2.0)
    _paid(tmp_path / "p2l" / "run" / "calls.jsonl", 0.5)
    assert p2_ledger.spent_usd(tmp_path / "p2") == pytest.approx(2.0)
    assert p2_ledger.spent_usd(tmp_path / "p2l") == pytest.approx(0.5)
    line = p2_ledger.summary_line(tmp_path / "p2l", 3.0)
    assert "$0.5000 of $3.00" in line


# ---- the ceiling raise ------------------------------------------------------------------------


def _raise(state: Path, step: str, to: float, log: Path) -> p2_caps.CeilingState:
    return p2_caps.raise_ceiling(state, step, to, "guard stop", p2_ledger.P2_LEDGER_CAP_USD, log)


def test_raise_accepts_p2e_to_7_50_and_effective_ceilings_read_it(tmp_path: Path) -> None:
    state, log = tmp_path / "state", tmp_path / "run_p2.log"
    _raise(state, "P2E", 7.50, log)
    assert p2_caps.effective_ceilings(state) == {"P2D": 0.50, "P2E": 7.50}
    assert p2_caps.ceiling_of(state, "P2E") == 7.50
    note = log.read_text(encoding="utf-8")
    assert " NOTE ceiling P2E raised to $7.50: guard stop" in note
    assert p2_caps.read_state(state).raises[0].step == "P2E"


def test_raise_refuses_a_sum_above_the_cap_and_a_value_below_the_default(tmp_path: Path) -> None:
    state, log = tmp_path / "state", tmp_path / "run_p2.log"
    with pytest.raises(ValueError, match="sum to at most"):
        _raise(state, "P2E", 7.51, log)
    with pytest.raises(ValueError, match="frozen default"):
        _raise(state, "P2E", 4.00, log)
    with pytest.raises(ValueError, match="step"):
        _raise(state, "P2X", 5.0, log)
    assert not (state / p2_caps.CEILINGS_FILE).exists()  # a refused raise leaves no trace
    with pytest.raises(ValueError, match="reason"):
        p2_caps.raise_ceiling(state, "P2E", 5.0, " ", 8.0, log)


def test_the_cli_raises_a_ceiling_and_prints_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["raise-ceiling", "--root", str(tmp_path), "--step", "P2E", "--to", "6", "--reason", "x"]
    assert launcher_p2.main(argv) == 0
    assert "6.0" in capsys.readouterr().out
    argv[argv.index("6")] = "7.6"
    assert launcher_p2.main(argv) == 1
    assert "ERROR" in capsys.readouterr().err


# ---- the E2E guard ----------------------------------------------------------------------------


def _plant_one_spend(e2e: Path, usd_each: float) -> None:
    for arm in ("d0", "d2", "d4"):
        for tier in ("CYP", "AG"):
            run = f"E2E-{tier}-H1000g22p1V-{arm}"
            _paid(e2e / arm / "live" / "runs" / run / "calls.jsonl", usd_each)


def test_guard_passes_under_the_ceiling_left(tmp_path: Path) -> None:
    e2e = tmp_path / "e2e"
    _plant_one_spend(e2e, 0.1)  # plant 1 paid $0.60; four more plants project $2.40
    projected, left = p2_ledger.check_e2e_projection(e2e, "H1000g22p1V", 5, 4.71)
    assert projected == pytest.approx(2.40)
    assert left == pytest.approx(4.11)


def test_guard_stops_over_the_ceiling_left(tmp_path: Path) -> None:
    e2e = tmp_path / "e2e"
    _plant_one_spend(e2e, 0.2427)  # plant 1 paid $1.456, as in the design's worst case
    with pytest.raises(LedgerExhausted, match="fit the"):
        p2_ledger.check_e2e_projection(e2e, "H1000g22p1V", 5, 4.71)


def test_the_guard_ignores_other_plants(tmp_path: Path) -> None:
    e2e = tmp_path / "e2e"
    _paid(e2e / "d0" / "live" / "runs" / "E2E-AG-H1000g22p2V-d0" / "calls.jsonl", 1.0)
    assert p2_ledger.plant_spend_usd(e2e, "H1000g22p1V") == 0.0
