"""P2L plan: the real ladder rungs, the H1 rule, and the write-once file."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from p2_fixtures import EXP0009

from plantgraph.qa.exp0009 import launcher_p2l, p2l_plan

PREREG = EXP0009 / "prereg"


@pytest.fixture(scope="module")
def plan() -> p2l_plan.P2LPlan:
    return p2l_plan.build_p2l_plan(PREREG / "seeds.json", PREREG / "plan.json")


def _prereg_copy(root: Path) -> None:
    """A tmp `prereg/` holding only the two inputs of the plan."""
    (root / "prereg").mkdir()
    for name in ("seeds.json", "plan.json"):
        (root / "prereg" / name).write_bytes((PREREG / name).read_bytes())


def test_the_real_plan_has_the_four_rungs_of_the_design(plan: p2l_plan.P2LPlan) -> None:
    rungs = plan.rungs
    assert [r.corpus_id for r in rungs] == ["H1g22", "H3g22", "H10g22", "H30g22"]
    assert [r.seed for r in rungs] == [5993, 5708, 5708, 5708]
    assert [r.n_units for r in rungs] == [1, 2, 6, 13]
    assert [r.predicted_sheets for r in rungs] == [2, 4, 10, 30]
    assert [r.predicted_process_sheets for r in rungs] == [1, 2, 8, 21]
    assert all(all(r.document_untagged) for r in rungs)
    assert [r.contextrag for r in rungs] == [True, True, True, False]
    assert plan.h1_candidates_tried == (5993,)
    assert plan.wall_plants == ("H100g22p1", "H1000g22p1")


def test_the_plan_records_the_hashes_of_its_inputs(plan: p2l_plan.P2LPlan) -> None:
    assert plan.seeds_sha256 == hashlib.sha256((PREREG / "seeds.json").read_bytes()).hexdigest()
    assert plan.plan_sha256 == hashlib.sha256((PREREG / "plan.json").read_bytes()).hexdigest()


def test_the_h1_rule_skips_a_candidate_with_two_process_sheets() -> None:
    assert p2l_plan.h1_seed((5048, 5006)) == 5006  # 5048 plans two process sheets


def test_the_h1_rule_refuses_an_empty_list() -> None:
    with pytest.raises(ValueError, match="one process sheet"):
        p2l_plan.h1_seed(())


def test_the_h1_rule_refuses_a_list_with_no_one_sheet_candidate() -> None:
    with pytest.raises(ValueError, match="5048"):
        p2l_plan.h1_seed((5048,))


def test_fewest_units_takes_the_first_size_that_reaches_the_target() -> None:
    assert p2l_plan.fewest_units_reaching(4, 5708) == 2
    with pytest.raises(ValueError, match="at least 1"):
        p2l_plan.fewest_units_reaching(0, 5708)


def test_write_refuses_an_existing_file_and_check_fails_on_one_byte(
    plan: p2l_plan.P2LPlan, tmp_path: Path
) -> None:
    path = tmp_path / "plan_p2l.json"
    p2l_plan.write_p2l_plan(path, plan)
    with pytest.raises(FileExistsError):
        p2l_plan.write_p2l_plan(path, plan)
    p2l_plan.check_p2l_plan(path, plan)  # unchanged file passes
    assert p2l_plan.read_p2l_plan(path) == plan
    data = bytearray(path.read_bytes())
    data[data.index(b"5993")] = ord("6")
    path.write_bytes(bytes(data))
    with pytest.raises(ValueError, match="recomputed"):
        p2l_plan.check_p2l_plan(path, plan)


def test_the_rung_lookup_names_the_choices_on_a_miss(plan: p2l_plan.P2LPlan) -> None:
    with pytest.raises(ValueError, match="H1g22"):
        plan.rung("H2g22")


def test_p2l_plan_command_writes_once_and_checks(tmp_path: Path) -> None:
    _prereg_copy(tmp_path)
    assert launcher_p2l.main(["p2l-plan", "--root", str(tmp_path)]) == 0
    assert launcher_p2l.main(["p2l-plan", "--root", str(tmp_path), "--check"]) == 0
    assert launcher_p2l.main(["p2l-plan", "--root", str(tmp_path)]) == 1  # never overwritten


def test_rung_list_prints_ids_ascending(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _prereg_copy(tmp_path)
    launcher_p2l.main(["p2l-plan", "--root", str(tmp_path)])
    capsys.readouterr()
    launcher_p2l.main(["rung-list", "--root", str(tmp_path)])
    assert capsys.readouterr().out.split() == ["H1g22", "H3g22", "H10g22", "H30g22"]
    launcher_p2l.main(["rung-list", "--root", str(tmp_path), "--contextrag"])
    assert capsys.readouterr().out.split() == ["H1g22", "H3g22", "H10g22"]
