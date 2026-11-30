"""The ladder's question files: drop the unavailable families, then find the common ones (P2LB).

The question tools of EXP-0008 (`sealed_set`, `per_family`) draw the sample. This module only
applies the pre-registered drop of five families the frozen system cannot answer (R4), and works
out which families every ladder size has, since X1's slope is fitted on those alone.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0001.report_cells import EXCLUDED_FAMILY
from plantgraph.qa.exp0009.questions import R_UNAVAILABLE
from plantgraph.qa.models import Question
from plantgraph.qa.questions.per_family import QUESTIONS_FILENAME, read_questions, write_questions


class DropCounts(BaseModel):
    """What `drop_unavailable` kept and dropped, per question family."""

    model_config = ConfigDict(frozen=True)

    kept: dict[str, int]
    dropped: dict[str, int]

    @property
    def n_kept(self) -> int:
        """Questions written."""
        return sum(self.kept.values())


def drop_unavailable(src: Path, out_dir: Path) -> DropCounts:
    """Write `src`'s questions without the `R_UNAVAILABLE` families; surviving lines are verbatim.

    Args:
        src: a `questions.jsonl` (the `per_family` output).
        out_dir: the folder that receives `questions.jsonl`.

    Raises:
        ValueError: no question survives.
    """
    questions, lines = read_questions(src)
    kept = [q for q in questions if q.family not in R_UNAVAILABLE]
    if not kept:
        raise ValueError(f"expected at least one question outside the dropped families in {src}")
    write_questions(out_dir, kept, lines)
    dropped = [q for q in questions if q.family in R_UNAVAILABLE]
    return DropCounts(kept=_by_family(kept), dropped=_by_family(dropped))


def _by_family(questions: Sequence[Question]) -> dict[str, int]:
    counts = Counter(q.family.value for q in questions)
    return dict(sorted(counts.items()))


def families_of(path: Path) -> frozenset[str]:
    """The family names a question file holds."""
    questions, _lines = read_questions(path)
    return frozenset(q.family.value for q in questions)


def common_families(question_files: Sequence[Path]) -> frozenset[str]:
    """The families present in every file, less the one the report always leaves out.

    This is the report's own rule (`report_cells.make_scopes`), so X1's scope is known before
    any money is spent.

    Raises:
        ValueError: no file was given.
    """
    if not question_files:
        raise ValueError("expected at least one question file, found none")
    shared = frozenset.intersection(*(families_of(path) for path in question_files))
    return shared - {EXCLUDED_FAMILY}


def count_in(path: Path, families: frozenset[str]) -> int:
    """How many questions of a file lie in `families`."""
    questions, _lines = read_questions(path)
    return sum(q.family.value in families for q in questions)


def require_lines_from(src: Path, out: Path) -> None:
    """Every line of `out` appears unchanged in `src`.

    Raises:
        ValueError: a line of `out` is not a line of `src`.
    """
    source_lines = set(src.read_bytes().decode("utf-8").splitlines())
    for line in out.read_bytes().decode("utf-8").splitlines():
        if line not in source_lines:
            raise ValueError(f"expected every line of {out} to be a line of {src}, found a change")


def question_file_of(root: Path, corpus_id: str) -> Path:
    """`<ladder root>/questions/<id>/questions.jsonl`, the file after the drop."""
    return root / "questions" / corpus_id / QUESTIONS_FILENAME
