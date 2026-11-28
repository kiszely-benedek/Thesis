"""The T18b launcher commands through the CLI: caps, estimate, spent, the guard and the D4 gate."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from p2_fixtures import REPO

from plantgraph.qa.exp0009 import launcher_p2, p2_plan

D4_FILE = REPO / "data/runs/exp0008/p3/H1000g21p1V/decisions/d4.json"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = launcher_p2.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out.strip(), captured.err.strip()


def _paid(path: Path, usd: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"response": {"from_cache": False, "cost_usd": usd}}
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")


def _write_plan(root: Path) -> None:
    (root / "prereg").mkdir(parents=True)
    specs = tuple(
        p2_plan.IdentitySpec22(v_id=f"H1000g22p{k}V", plant_id=f"H1000g22p{k}", seed=k, n_units=9)
        for k in range(1, 6)
    )
    plan = p2_plan.P2Plan(
        identity=specs, seeds_sha256="s", plan_sha256="p", taus_sha256="t", headline_n=180
    )
    p2_plan.write_p2_plan(root / "prereg" / p2_plan.PLAN_P2_FILE, plan)


def test_run_cap_prints_the_cap_of_235_questions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    questions = tmp_path / "q.jsonl"
    questions.write_text("{}\n" * 235, encoding="utf-8")
    base = ["--root", str(tmp_path), "--questions", str(questions)]
    assert _run(capsys, "run-cap", "--tier", "cyp", *base) == (0, "0.2225", "")
    assert _run(capsys, "run-cap", "--tier", "ag", *base)[1] == "0.5055"


def test_run_cap_is_cut_to_the_ceiling_left_and_adds_a_resume(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    questions = tmp_path / "q.jsonl"
    questions.write_text("{}\n" * 235, encoding="utf-8")
    run = tmp_path / "p2/identity/e2e/d0/live/runs/E2E-AG-V-d0"
    _paid(run / "calls.jsonl", 4.60)  # $0.11 of the $4.71 ceiling is left
    base = ["run-cap", "--tier", "ag", "--root", str(tmp_path), "--questions", str(questions)]
    assert _run(capsys, *base)[1] == "0.11"
    assert _run(capsys, *base, "--run-dir", str(run))[1] == "4.71"  # spent 4.60 + 0.11


def test_run_cap_fails_when_the_step_has_no_money(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    questions = tmp_path / "q.jsonl"
    questions.write_text("{}\n" * 5, encoding="utf-8")
    _paid(tmp_path / "p2/identity/e2e/d0/live/runs/r/calls.jsonl", 4.71)
    code, _, err = _run(capsys, "run-cap", "--tier", "cyp", "--root", str(tmp_path),
                        "--questions", str(questions))  # fmt: skip
    assert code == 1 and "step ceiling" in err


def test_d4_cap_is_cut_to_the_p2d_ceiling(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(capsys, "d4-cap", "--root", str(tmp_path), "--candidates", "2453")[1] == "0.5"
    assert _run(capsys, "d4-cap", "--root", str(tmp_path), "--candidates", "1000")[1] == "0.2565"


def test_estimate_and_spent_print_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _paid(tmp_path / "p2/identity/deciders/V/decisions/d4_llm_calls.jsonl", 0.25)
    _, out, _ = _run(capsys, "estimate", "--root", str(tmp_path), "--balance-usd", "14.02")
    assert "P2D $0.28" in out and "P2E $3.14" in out and "= $3.42" in out
    assert "balance $14.02" in out and "$0.2500 of $8.00" in out
    assert _run(capsys, "spent", "--root", str(tmp_path))[1] == "P2 $0.2500 of $8.00 (left $7.7500)"


def test_project_e2e_passes_and_stops(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_plan(tmp_path)
    runs = tmp_path / "p2/identity/e2e/d0/live/runs"
    _paid(runs / "E2E-CYP-H1000g22p1V-d0/calls.jsonl", 0.5)
    argv = ["project-e2e", "--root", str(tmp_path), "--v", "H1000g22p1V"]
    code, out, _ = _run(capsys, *argv)
    assert code == 0 and "projected $2.00" in out
    _paid(runs / "E2E-AG-H1000g22p1V-d0/calls.jsonl", 1.0)  # plant 1 now $1.50: 4 x = $6.00
    code, _, err = _run(capsys, *argv)
    assert code == 1 and "fit the" in err
    args = [
        "raise-ceiling",
        "--root",
        str(tmp_path),
        "--step",
        "P2E",
        "--to",
        "7.5",
        "--reason",
        "r",
    ]
    assert _run(capsys, *args)[0] == 0
    assert _run(capsys, *argv)[0] == 0  # the raised ceiling lets the guard pass


def _d4_dir(root: Path, rate: float | None) -> None:
    document = json.loads(D4_FILE.read_text(encoding="utf-8"))
    document["llm"]["parse_failure_rate"] = rate
    target = root / "p2/identity/deciders/H1000g22p1V/decisions/d4.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(document), encoding="utf-8")


@pytest.mark.parametrize(("rate", "code"), [(0.0, 0), (0.02, 0), (0.021, 1), (None, 1)])
def test_d4_gate_limit_is_two_percent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rate: float | None, code: int
) -> None:
    _d4_dir(tmp_path, rate)
    result = _run(capsys, "d4-gate", "--root", str(tmp_path), "--v", "H1000g22p1V")
    assert result[0] == code
    assert (code == 0) or "parse-failure rate" in result[2]


def test_d4_gate_fails_when_d4_has_not_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = _run(capsys, "d4-gate", "--root", str(tmp_path), "--v", "H1000g22p1V")
    assert code == 1 and "d4.json" in err
