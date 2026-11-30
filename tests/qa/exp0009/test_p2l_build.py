"""P2L build, questions and load reuse, on one tiny dev-seed rung (no Neo4j)."""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path
from tempfile import mkdtemp
from unittest.mock import patch

import pytest

from plantgraph.qa.exp0009 import launcher_p2l, load, p2l_build, p2l_plan, p2l_questions
from plantgraph.qa.exp0009.questions import R_UNAVAILABLE
from plantgraph.qa.questions import per_family, sealed_set

SEED = 1  # a dev seed: below 1000, so no drawn-seed check applies
DROPPED = {family.value for family in R_UNAVAILABLE}
#: `sealed_set.require_test_corpus` accepts g2 and g21 ids only, so it refuses `H3g22` (finding of
#: T19a, reported to the architect). Everything after that check works on a v2.2 plant, which the
#: draw below shows by widening the pattern for the duration of the call only.
V22_ID = re.compile(r"H\d+(g2(d\d+)?|g2[12](p\d+)?(d\d+)?)?")


@cache
def tiny() -> tuple[p2l_plan.LadderRung22, Path, p2l_build.RungGates]:
    """A small rung built once: the rung, its ladder root and its gates."""
    n_units = p2l_plan.fewest_units_reaching(3, SEED)
    rung = p2l_plan.make_rung("H3g22", 3, SEED, "fewest_units_reaching", n_units)
    root = Path(mkdtemp(prefix="p2l-ladder-"))
    return rung, root, p2l_build.build_rung(rung, root, None)


def _sealed_set_args(corpus_id: str, ingest: Path, root: Path) -> list[str]:
    return [
        "--corpus-id", corpus_id, "--ingest-json", str(ingest), "--seed", "41",
        "--n-per-bin", "2", "--n-unanswerable", "2", "--n-per-family", "1",
        "--n-per-wording", "1", "--sample-seed", "20261101",
        "--out", str(root / "qfull" / corpus_id), "--pool-out", str(root / "qpool" / corpus_id),
    ]  # fmt: skip


@cache
def drawn_questions() -> Path:
    """`sealed_set` then `per_family` with EXP-0008's smoke parameters; returns the qsel file."""
    rung, root, _gates = tiny()
    ingest = root / "corpora" / rung.corpus_id / "ingest.json"
    full = root / "qfull" / rung.corpus_id
    with patch.object(sealed_set, "_TEST_CORPUS_ID", V22_ID):
        sealed_set.main(_sealed_set_args(rung.corpus_id, ingest, root))
    per_family.main([
        "--in", str(full / "questions.jsonl"), "--splits", str(full / "splits.json"),
        "--only-splits", "dev-old,dev-new", "--n", "1", "--seed", "20261101",
        "--out", str(root / "qsel" / rung.corpus_id),
    ])  # fmt: skip
    return root / "qsel" / rung.corpus_id / "questions.jsonl"


def test_every_build_gate_passes() -> None:
    rung, root, gates = tiny()
    assert gates.passed, gates.failures()
    names = [r.gate for r in gates.results]
    assert names == ["G0c-rules", "G0c-validation", "G0g", "G0k-ladder", "line-view"]
    saved = (root / "corpora" / rung.corpus_id / "gates.json").read_text(encoding="utf-8")
    assert p2l_build.RungGates.model_validate_json(saved) == gates


def test_the_recorded_generator_config_has_every_document_untagged() -> None:
    rung, root, _gates = tiny()
    text = (root / "corpora" / rung.corpus_id / "ingest.json").read_text(encoding="utf-8")
    flags = json.loads(text)["config"]["generator"]["handbook"]["document_untagged"]
    assert flags and all(flags)


def test_g0k_ladder_fails_when_the_prediction_is_altered() -> None:
    rung, root, _gates = tiny()
    ingest = root / "corpora" / rung.corpus_id / "ingest.json"
    wrong_total = rung.model_copy(update={"predicted_sheets": rung.predicted_sheets + 1})
    result = p2l_build.g0k_ladder(wrong_total, ingest)
    assert not result.passed and "predicted" in result.detail
    wrong_process = rung.model_copy(update={"predicted_process_sheets": 99})
    assert not p2l_build.g0k_ladder(wrong_process, ingest).passed


def test_the_build_refuses_an_existing_folder() -> None:
    rung, root, _gates = tiny()
    with pytest.raises(FileExistsError, match="H3g22"):
        p2l_build.build_rung(rung, root, None)


def test_the_question_tools_run_and_the_drop_keeps_lines_byte_identical() -> None:
    rung, root, _gates = tiny()
    source = drawn_questions()
    out_dir = root / "questions" / rung.corpus_id
    counts = p2l_questions.drop_unavailable(source, out_dir)
    kept_lines = (out_dir / "questions.jsonl").read_bytes().decode("utf-8").splitlines()
    source_lines = source.read_bytes().decode("utf-8").splitlines()
    assert counts.n_kept == len(kept_lines) > 0
    assert len(kept_lines) + sum(counts.dropped.values()) == len(source_lines)
    assert kept_lines == [
        line for line in source_lines if json.loads(line)["family"] not in DROPPED
    ]
    assert not DROPPED & set(counts.kept)
    p2l_questions.require_lines_from(source, out_dir / "questions.jsonl")


def test_sealed_set_refuses_a_v22_ladder_id_as_it_stands() -> None:
    """A tripwire for the open finding: when the frozen id check accepts g22, drop this test."""
    rung, root, _gates = tiny()
    ingest = root / "corpora" / rung.corpus_id / "ingest.json"
    with pytest.raises(ValueError, match="test corpus id"):
        sealed_set.main(_sealed_set_args(rung.corpus_id, ingest, root))


def _question_file(path: Path, families: list[str]) -> Path:
    base = json.loads(drawn_questions().read_text(encoding="utf-8").splitlines()[0])
    rows = [{**base, "question_id": f"q{i}", "family": f} for i, f in enumerate(families)]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def test_the_drop_refuses_a_file_with_nothing_left(tmp_path: Path) -> None:
    source = _question_file(tmp_path / "in.jsonl", ["UPSTREAM_ISOLATION", "UPSTREAM_SOURCES"])
    with pytest.raises(ValueError, match="at least one question"):
        p2l_questions.drop_unavailable(source, tmp_path / "out")


def test_the_drop_removes_exactly_the_dropped_families(tmp_path: Path) -> None:
    source = _question_file(tmp_path / "in.jsonl", ["CONNECTED", "UPSTREAM_ISOLATION"])
    counts = p2l_questions.drop_unavailable(source, tmp_path / "out")
    assert counts.kept == {"CONNECTED": 1} and counts.dropped == {"UPSTREAM_ISOLATION": 1}


def test_common_families_is_the_intersection_without_the_excluded_one(tmp_path: Path) -> None:
    a = _question_file(tmp_path / "a.jsonl", ["CONNECTED", "LOOP_ACTUATED_VALVE", "SAME_UNIT"])
    b = _question_file(tmp_path / "b.jsonl", ["CONNECTED", "LOOP_ACTUATED_VALVE", "CONNECTED"])
    common = p2l_questions.common_families([a, b])
    assert common == {"CONNECTED"}
    assert p2l_questions.count_in(b, common) == 2
    with pytest.raises(ValueError, match="at least one"):
        p2l_questions.common_families([])


def test_load_a_writes_the_neo4j_and_cypher_copies_for_a_ladder_rung() -> None:
    rung, root, _gates = tiny()
    loaded = load.load_a(root, rung.corpus_id, None)  # files only: no database
    assert loaded == root / "neo4jplant" / rung.corpus_id / "ingest.json"
    kept = root / load.CYPCORP / rung.corpus_id / "ingest.json"
    assert kept.is_file()
    assert json.loads(loaded.read_text(encoding="utf-8"))["store_profile"] == "plant_lines"


def test_a_command_on_a_root_without_a_plan_fails_with_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert launcher_p2l.main(["ladder-build", "--root", str(tmp_path), "--rung", "H1g22"]) == 1
    assert "ERROR" in capsys.readouterr().err
