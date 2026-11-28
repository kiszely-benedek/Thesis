"""The question file the identity arm asks: a sealed plant's A2 file with the X questions removed.

A **sealed plant** is one of the five 1,000-sheet plants drawn before any run; its question file
was frozen then (`D10.sha256`). The identity arm (stage P2) asks only the scope-R questions
(R5 of PREREG_P2), which are the A2 file minus the five X families. Each kept line is copied byte
for byte, so the rehomed copy that the end-to-end run reads still traces to the frozen file.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from plantgraph.qa.exp0009.analysis_scope import X_FAMILIES, r_headline_ids
from plantgraph.qa.exp0009.build import sha256_of_file
from plantgraph.qa.exp0009.freeze import read_hash_file
from plantgraph.qa.models import Question

QUESTIONS_FILE, SPLITS_FILE = "questions.jsonl", "splits.json"
#: scope-R questions of every sealed 1,000-sheet plant (275 in the A2 file less 40 X), R5
EXPECTED_R_COUNT = 235


def _a2_path(root: Path, plant_id: str) -> Path:
    return root / "questions" / plant_id / QUESTIONS_FILE


def identity_source_path(root: Path, plant_id: str) -> Path:
    """Where the R-only file of `plant_id` is written: `p2/identity/source/<id>/questions.jsonl`."""
    return root / "p2" / "identity" / "source" / plant_id / QUESTIONS_FILE


def require_frozen_a2_file(root: Path, plant_id: str, d10: Path) -> None:
    """The A2 file hashes as the line of `d10` (the frozen question files) says.

    Raises:
        ValueError: `d10` has no line for the file, or the digest differs.
    """
    path = _a2_path(root, plant_id)
    # D10 names files by repo-relative path; `root` may be absolute, so match on the path's tail
    recorded = [d for name, d in read_hash_file(d10).items() if path.as_posix().endswith(name)]
    if len(recorded) != 1:
        raise ValueError(
            f"expected {d10} to have one line for {path.as_posix()}, found {len(recorded)}"
        )
    found = sha256_of_file(path)
    if found != recorded[0]:
        raise ValueError(f"expected {path} to have sha256 {recorded[0]} (D10), found {found}")


def _split_lines(path: Path) -> list[bytes]:
    return path.read_bytes().splitlines(keepends=True)


def _is_scope_r(line: bytes) -> bool:
    return Question.model_validate_json(line).family not in X_FAMILIES


def scope_r_lines(path: Path) -> list[bytes]:
    """The lines of a question file that are not X questions, bytes untouched."""
    return [line for line in _split_lines(path) if _is_scope_r(line)]


def _read_splits(path: Path) -> dict[str, str]:
    """Question id -> split name. Read raw: the A2 file also holds the X splits."""
    splits: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return splits


def headline_count(root: Path, plant_id: str) -> int:
    """How many scope-R headline questions the plant's A2 file holds (the scored scope, 180)."""
    folder = root / "questions" / plant_id
    questions = [Question.model_validate_json(x) for x in _split_lines(folder / QUESTIONS_FILE)]
    return len(r_headline_ids(questions, _read_splits(folder / SPLITS_FILE)))


def _scope_r_splits(root: Path, plant_id: str, lines: Sequence[bytes]) -> bytes:
    """The A2 `splits.json` cut to the kept questions, in the GLM arm's format."""
    kept = {Question.model_validate_json(line).question_id for line in lines}
    splits = _read_splits(root / "questions" / plant_id / SPLITS_FILE)
    document = json.dumps({q: s for q, s in splits.items() if q in kept}, indent=2, sort_keys=True)
    return (document + "\n").encode("utf-8")


def _write_new(path: Path, lines: Sequence[bytes]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:  # mode "x": a measurement input is never overwritten
        handle.writelines(lines)


def identity_source(root: Path, plant_id: str, d10: Path) -> Path:
    """Write the R-only `questions.jsonl` and `splits.json` of `plant_id`; return the first.

    The report reads the splits to find the headline questions, so they are cut the same way.

    Raises:
        ValueError: the A2 file is not the frozen one, or the R count is not 235.
        FileExistsError: the R-only file already exists.
    """
    require_frozen_a2_file(root, plant_id, d10)
    lines = scope_r_lines(_a2_path(root, plant_id))
    if len(lines) != EXPECTED_R_COUNT:
        raise ValueError(
            f"expected {EXPECTED_R_COUNT} scope-R questions for {plant_id}, found {len(lines)}"
        )
    target = identity_source_path(root, plant_id)
    _write_new(target, lines)
    _write_new(target.with_name(SPLITS_FILE), [_scope_r_splits(root, plant_id, lines)])
    return target
