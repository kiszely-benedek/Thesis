"""P2 identity source: the A2 question file minus the X questions, byte for byte."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from p2_fixtures import EXP0009

from plantgraph.qa.exp0009 import identity_source
from plantgraph.qa.models import Question

PLANT = "H1000g22p1"
D10 = EXP0009 / "D10.sha256"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A private root, laid out so that the real D10 lines match its question file's tail."""
    root = tmp_path / "data" / "runs" / "exp0009"
    shutil.copytree(EXP0009 / "questions" / PLANT, root / "questions" / PLANT)
    return root


def test_p2_source_writes_235_scope_r_lines_identical_to_the_source(root: Path) -> None:
    source = (root / "questions" / PLANT / "questions.jsonl").read_bytes().splitlines(True)
    path = identity_source.identity_source(root, PLANT, D10)
    written = path.read_bytes().splitlines(keepends=True)
    assert len(written) == 235 == identity_source.EXPECTED_R_COUNT
    assert set(written) <= set(source)  # every kept line is an unchanged source line
    families = {Question.model_validate_json(line).family for line in written}
    assert families.isdisjoint(identity_source.X_FAMILIES)
    assert path == identity_source.identity_source_path(root, PLANT)


def test_p2_source_headline_count_is_180(root: Path) -> None:
    assert identity_source.headline_count(root, PLANT) == 180


def test_p2_source_refuses_to_overwrite(root: Path) -> None:
    identity_source.identity_source(root, PLANT, D10)
    with pytest.raises(FileExistsError):
        identity_source.identity_source(root, PLANT, D10)


def _flip_first_digit(line: str) -> str:
    return ("0" if line[0] != "0" else "1") + line[1:]


def test_p2_source_fails_when_the_d10_line_is_spoiled(root: Path, tmp_path: Path) -> None:
    spoiled = tmp_path / "D10.sha256"
    lines = D10.read_text(encoding="utf-8").splitlines()
    target = f"questions/{PLANT}/questions.jsonl"
    # flip the first hex digit of the one line that names this plant's question file
    lines = [
        ("0" if line[0] != "0" else "1") + line[1:] if line.endswith(target) else line
        for line in lines
    ]
    spoiled.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sha256"):
        identity_source.identity_source(root, PLANT, spoiled)
    assert not identity_source.identity_source_path(root, PLANT).exists()


def test_p2_source_fails_when_d10_has_no_line(root: Path, tmp_path: Path) -> None:
    empty = tmp_path / "D10.sha256"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="one line"):
        identity_source.identity_source(root, PLANT, empty)


def test_p2_source_splits_cover_exactly_the_kept_questions(root: Path) -> None:
    import json

    path = identity_source.identity_source(root, PLANT, D10)
    kept = {Question.model_validate_json(x).question_id for x in path.read_bytes().splitlines()}
    splits = json.loads(path.with_name("splits.json").read_text(encoding="utf-8"))
    assert set(splits) == kept
    assert not {s for s in splits.values() if s.startswith("x-")}
