"""P2 plan: five V corpora from the real seeds and plan; written once; checked byte for byte."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest
from p2_fixtures import EXP0009, TAUS

from plantgraph.qa.exp0009 import launcher_p2, p2_plan

SEEDS = (5791, 5827, 5738, 5568, 5945)
N_UNITS = (468, 558, 533, 531, 506)


@pytest.fixture(scope="module")
def plan() -> p2_plan.P2Plan:
    return p2_plan.build_p2_plan(EXP0009, TAUS)


def test_p2_plan_has_the_five_sealed_plants(plan: p2_plan.P2Plan) -> None:
    assert [s.v_id for s in plan.identity] == [f"H1000g22p{k}V" for k in range(1, 6)]
    assert [s.plant_id for s in plan.identity] == [f"H1000g22p{k}" for k in range(1, 6)]
    assert tuple(s.seed for s in plan.identity) == SEEDS
    assert tuple(s.n_units for s in plan.identity) == N_UNITS
    assert {s.families for s in plan.identity} == {("format", "naming")}
    assert {s.duplication_rate for s in plan.identity} == {0.25}


def test_p2_plan_headline_and_hashes(plan: p2_plan.P2Plan) -> None:
    assert plan.headline_n == 180
    assert plan.taus_sha256 == hashlib.sha256(TAUS.read_bytes()).hexdigest()
    seeds = (EXP0009 / "prereg" / "seeds.json").read_bytes()
    assert plan.seeds_sha256 == hashlib.sha256(seeds).hexdigest()


def test_p2_plan_write_refuses_an_existing_file(plan: p2_plan.P2Plan, tmp_path: Path) -> None:
    path = tmp_path / "plan_p2.json"
    p2_plan.write_p2_plan(path, plan)
    with pytest.raises(FileExistsError):
        p2_plan.write_p2_plan(path, plan)
    assert p2_plan.read_p2_plan(path) == plan


def test_p2_plan_check_fails_on_a_one_byte_change(plan: p2_plan.P2Plan, tmp_path: Path) -> None:
    path = tmp_path / "plan_p2.json"
    p2_plan.write_p2_plan(path, plan)
    p2_plan.check_p2_plan(path, plan)  # unchanged file passes
    data = bytearray(path.read_bytes())
    data[data.index(b"5791")] = ord("6")  # one byte of the first seed
    path.write_bytes(bytes(data))
    with pytest.raises(ValueError, match="recomputed"):
        p2_plan.check_p2_plan(path, plan)


def test_p2_plan_spec_of_names_the_choices_on_a_miss(plan: p2_plan.P2Plan) -> None:
    with pytest.raises(ValueError, match="H1000g22p9V"):
        plan.spec_of("H1000g22p9V")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A private EXP-0009 folder holding what `p2-plan` and `identity-source` read."""
    tmp_path = tmp_path / "data" / "runs" / "exp0009"  # D10's lines are matched on this tail
    (tmp_path / "prereg").mkdir(parents=True)
    shutil.copyfile(EXP0009 / "D10.sha256", tmp_path / "D10.sha256")
    for name in ("seeds.json", "plan.json"):
        shutil.copyfile(EXP0009 / "prereg" / name, tmp_path / "prereg" / name)
    for k in range(1, 6):
        shutil.copytree(
            EXP0009 / "questions" / f"H1000g22p{k}", tmp_path / "questions" / f"H1000g22p{k}"
        )
    (tmp_path / "inputs_p2").mkdir()
    shutil.copyfile(TAUS, tmp_path / "inputs_p2" / "taus.json")
    return tmp_path


def test_p2_plan_cli_writes_once_then_checks(root: Path) -> None:
    assert launcher_p2.main(["p2-plan", "--root", str(root)]) == 0
    assert launcher_p2.main(["p2-plan", "--root", str(root), "--check"]) == 0
    assert launcher_p2.main(["p2-plan", "--root", str(root)]) == 1  # never overwritten


def test_p2_plan_cli_check_fails_after_an_input_changes(root: Path) -> None:
    launcher_p2.main(["p2-plan", "--root", str(root)])
    taus = root / "inputs_p2" / "taus.json"
    taus.write_bytes(taus.read_bytes() + b" ")
    assert launcher_p2.main(["p2-plan", "--root", str(root), "--check"]) == 1


def test_p2_corpus_spec_of_uses_the_sealed_plants_generator(root: Path) -> None:
    from plantgraph.qa.exp0009 import launcher_p2_commands as c

    launcher_p2.main(["p2-plan", "--root", str(root)])
    spec = c.corpus_spec_of(root, "H1000g22p2V")
    assert (spec.corpus_id, spec.seed, spec.generator.n_units) == ("H1000g22p2V", 5827, 558)


def test_p2_identity_source_cli_checks_the_planned_headline_count(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    launcher_p2.main(["p2-plan", "--root", str(root)])
    args = ["identity-source", "--root", str(root), "--plant", "H1000g22p3"]
    assert launcher_p2.main(args) == 0
    assert "235 questions, headline 180" in capsys.readouterr().out
    assert launcher_p2.main(args) == 1  # the R-only file is never rewritten
