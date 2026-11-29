"""The smoke's stand-ins for `p2-plan` and `identity-source`: the real files, shortened."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from p2_fixtures import EXP0009, TAUS

from plantgraph.benchmark.v2.planner import plan_plant
from plantgraph.qa.exp0009 import identity_source, p2_smoke
from plantgraph.qa.exp0009.build import sha256_of_file
from plantgraph.qa.exp0009.draw import real_document_flags
from plantgraph.qa.exp0009.p2_plan import P2Plan, read_p2_plan
from plantgraph.qa.exp0009.plan import Exp0009Plan, Role
from plantgraph.qa.exp0009.smoke_plan import smoke_plan, smoke_prior_text
from plantgraph.qa.models import Question

PLANTS = [f"H1000g22p{k}" for k in range(1, 6)]
KEPT_LINES = 90  # the real files have 275; a smoke's have about a hundred


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A root shaped like the smoke's: the five sealed plants' question files cut to KEPT_LINES."""
    root = tmp_path / "smoke"
    # the real prereg folder gains P2's written-once files as the stage runs; a smoke root has none
    p2_written = ("E10*", "E11*", "P2.sha256", "plan_p2.json", "PREREG_P2.md")
    shutil.copytree(EXP0009 / "prereg", root / "prereg", ignore=shutil.ignore_patterns(*p2_written))
    (root / "inputs_p2").mkdir()
    shutil.copy(TAUS, root / "inputs_p2" / "taus.json")
    d10_lines = []
    for plant in PLANTS:
        folder = root / "questions" / plant
        shutil.copytree(EXP0009 / "questions" / plant, folder)
        file = folder / "questions.jsonl"
        kept = file.read_bytes().splitlines(keepends=True)[:KEPT_LINES]
        file.write_bytes(b"".join(kept))
        d10_lines.append(f"{sha256_of_file(file)} *{file.as_posix()}\n")
    (root / "D10.sha256").write_bytes("".join(d10_lines).encode("utf-8"))
    return root


def _n_scope_r(root: Path, plant: str) -> int:
    path = root / "questions" / plant / "questions.jsonl"
    lines = path.read_bytes().splitlines()
    return sum(
        Question.model_validate_json(x).family not in identity_source.X_FAMILIES for x in lines
    )


def test_the_smoke_source_keeps_exactly_the_scope_r_lines_it_finds(root: Path) -> None:
    path = p2_smoke.smoke_identity_source(root, PLANTS[0])
    written = path.read_bytes().splitlines()
    assert len(written) == _n_scope_r(root, PLANTS[0]) != identity_source.EXPECTED_R_COUNT
    assert path.with_name("splits.json").is_file()


def test_the_registered_count_is_back_after_the_smoke_source(root: Path) -> None:
    p2_smoke.smoke_identity_source(root, PLANTS[0])
    assert identity_source.EXPECTED_R_COUNT == 235


def test_the_smoke_source_still_refuses_to_overwrite(root: Path) -> None:
    p2_smoke.smoke_identity_source(root, PLANTS[0])
    with pytest.raises(FileExistsError):
        p2_smoke.smoke_identity_source(root, PLANTS[0])


def test_the_smoke_source_still_checks_the_d10_line(root: Path) -> None:
    (root / "D10.sha256").write_bytes(b"")
    with pytest.raises(ValueError, match="one line"):
        p2_smoke.smoke_identity_source(root, PLANTS[0])


def test_the_smoke_plan_names_the_five_v_corpora_and_the_smallest_headline_count(
    root: Path,
) -> None:
    plan = p2_smoke.smoke_p2_plan(root)
    assert [s.v_id for s in plan.identity] == [p + "V" for p in PLANTS]
    counts = [identity_source.headline_count(root, p) for p in PLANTS]
    assert plan.headline_n == min(counts)


def test_the_smoke_cli_writes_the_plan_once(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p2_smoke.main(["plan", "--root", str(root)])
    assert isinstance(read_p2_plan(root / "prereg" / "plan_p2.json"), P2Plan)
    with pytest.raises(FileExistsError):
        p2_smoke.main(["plan", "--root", str(root)])
    capsys.readouterr()


def test_the_smoke_cli_source_needs_a_plant(root: Path) -> None:
    with pytest.raises(SystemExit):
        p2_smoke.main(["source", "--root", str(root)])


def test_enlarge_gives_only_the_sealed_1000_sheet_plants_eight_units(tmp_path: Path) -> None:
    prereg = tmp_path / "prereg"
    prereg.mkdir()
    plan = smoke_plan(smoke_prior_text())
    (prereg / "plan.json").write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
    p2_smoke.enlarge_smoke_plan(prereg)
    bigger = Exp0009Plan.model_validate_json((prereg / "plan.json").read_text(encoding="utf-8"))
    for before, after in zip(plan.plants, bigger.plants, strict=True):
        if before.role is Role.SEALED and before.scale == 1000:
            assert after.n_units == p2_smoke.ENLARGED_UNITS
            assert len(after.document_untagged) == len(real_document_flags(8, after.seed))
            config = after.generator_config()
            assert after.predicted_sheets == plan_plant(config).sheet_count
        else:
            assert after == before
