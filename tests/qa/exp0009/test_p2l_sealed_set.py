"""The question wrapper of stage P2L: identical to the frozen CLI except for the corpus-id check."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path
from tempfile import mkdtemp

import pytest
from p2_fixtures import EXP0009

from plantgraph.qa.exp0009 import p2l_build, p2l_plan, p2l_sealed_set
from plantgraph.qa.questions import sealed_set

SEED = 1  # a dev seed: below 1000, so no drawn-seed check applies
PREREG = EXP0009 / "prereg"
POOL_FILES = ("questions.jsonl", "availability.json")
SEALED_FILES = ("questions.jsonl", "splits.json", "availability.json")


@cache
def built_rung(corpus_id: str) -> tuple[p2l_plan.LadderRung22, Path]:
    """The same tiny 4-sheet plant built under `corpus_id`; returns the rung and its ingest.json."""
    n_units = p2l_plan.fewest_units_reaching(3, SEED)
    rung = p2l_plan.make_rung(corpus_id, 3, SEED, "fewest_units_reaching", n_units)
    root = Path(mkdtemp(prefix="p2l-wrapper-"))
    gates = p2l_build.build_rung(rung, root, None)
    assert gates.passed, gates.failures()
    return rung, root / "corpora" / corpus_id / "ingest.json"


def _plan_naming(tmp_path: Path, *rungs: p2l_plan.LadderRung22) -> Path:
    """A plan file whose rungs are the given ones (the other fields are placeholders)."""
    plan = p2l_plan.P2LPlan(
        rungs=rungs,
        h1_candidates_tried=(SEED,),
        wall_plants=("H100g22p1", "H1000g22p1"),
        seeds_sha256="0" * 64,
        plan_sha256="0" * 64,
    )
    path = tmp_path / "plan_p2l.json"
    p2l_plan.write_p2l_plan(path, plan)
    return path


def _args(corpus_id: str, ingest: Path, out_root: Path) -> list[str]:
    """The EXP-0008 smoke parameters of `sealed_set`."""
    return [
        "--corpus-id", corpus_id, "--ingest-json", str(ingest), "--seed", "41",
        "--n-per-bin", "2", "--n-unanswerable", "2", "--n-per-family", "1",
        "--n-per-wording", "1", "--sample-seed", "20261101",
        "--out", str(out_root / "out"), "--pool-out", str(out_root / "pool"),
    ]  # fmt: skip


#: the pool's availability.json records wall-clock seconds, which differ between any two runs
_CLOCK = re.compile(rb'"build_seconds": [0-9.e-]+')


def _same_bytes(a: Path, b: Path, names: tuple[str, ...]) -> None:
    for name in names:
        left, right = ((p / name).read_bytes() for p in (a, b))
        assert _CLOCK.sub(b"", left) == _CLOCK.sub(b"", right), name


def test_the_wrapper_writes_the_bytes_the_frozen_cli_writes(tmp_path: Path) -> None:
    rung, ingest = built_rung("H3g21")  # an id the frozen pattern accepts
    plan = _plan_naming(tmp_path, rung)
    frozen, wrapped = tmp_path / "frozen", tmp_path / "wrapped"
    sealed_set.main(_args("H3g21", ingest, frozen))
    p2l_sealed_set.main([*_args("H3g21", ingest, wrapped), "--plan", str(plan)])
    _same_bytes(frozen / "pool", wrapped / "pool", POOL_FILES)
    _same_bytes(frozen / "out", wrapped / "out", SEALED_FILES)


def test_a_ladder_id_passes_the_wrapper_while_the_frozen_check_still_refuses_it(
    tmp_path: Path,
) -> None:
    """Regression record (ADR-0072 amendment): drop this test if the frozen check accepts g22."""
    rung, ingest = built_rung("H3g22")
    with pytest.raises(ValueError, match="test corpus id"):
        sealed_set.require_test_corpus("H3g22")
    plan = _plan_naming(tmp_path, rung)
    p2l_sealed_set.main([*_args("H3g22", ingest, tmp_path), "--plan", str(plan)])
    assert (tmp_path / "out" / "questions.jsonl").stat().st_size > 0


@pytest.fixture(scope="module")
def real_plan_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The plan `p2l-plan` would write, in a tmp folder (the real file is not written yet)."""
    plan = p2l_plan.build_p2l_plan(PREREG / "seeds.json", PREREG / "plan.json")
    path = tmp_path_factory.mktemp("plan") / "plan_p2l.json"
    p2l_plan.write_p2l_plan(path, plan)
    return path


@pytest.mark.parametrize("corpus_id", ["H3g21", "D100g22", "H1000g22p1"])
def test_the_wrapper_refuses_an_id_outside_the_plan(real_plan_file: Path, corpus_id: str) -> None:
    plan = p2l_sealed_set.read_plan(real_plan_file)
    with pytest.raises(ValueError, match="ladder corpus id"):
        p2l_sealed_set.require_ladder_corpus(corpus_id, plan)


def test_the_wrapper_refuses_before_reading_the_corpus(
    real_plan_file: Path, tmp_path: Path
) -> None:
    args = _args("H3g21", tmp_path / "no_such_ingest.json", tmp_path)
    with pytest.raises(ValueError, match="ladder corpus id"):
        p2l_sealed_set.main([*args, "--plan", str(real_plan_file)])


def test_the_wrapper_refuses_an_unreadable_plan(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(ValueError, match="readable ladder plan"):
        p2l_sealed_set.read_plan(missing)
    garbage = tmp_path / "garbage.json"
    garbage.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="readable ladder plan"):
        p2l_sealed_set.read_plan(garbage)
