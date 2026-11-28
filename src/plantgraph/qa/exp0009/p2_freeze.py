"""Stage P2's freeze (E11, P2.sha256, D11) and its readiness rules (design §6, P2F).

**Freeze** means: from this point nothing that decides what a paid run does may change. Stage P2F
proves it by hashing every such file before the first paid call. The git facts arrive as plain
values (`ReadinessFacts`), so each rule is a function a test runs without a repository. The freeze
id (`E11`) and the file lists are arguments, so a later stage (`E12`) reuses the writers. The pure
helpers of EXP-0008's freeze are imported, not copied.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0008.freeze import FreezeRefused, write_hash_file

SCRIPTS = "data/runs/exp0009"
#: What decides a paid run: the source (not the demo), every P1 and P2 script, the inputs, the pins.
P2_FROZEN_PATHS = (
    "src", ":!src/plantgraph/demo", "scripts/audit_export_subgraphs.py",
    f"{SCRIPTS}/run_all.sh", f"{SCRIPTS}/lib.sh", f"{SCRIPTS}/lib_plants.sh",
    f"{SCRIPTS}/lib_runs.sh", f"{SCRIPTS}/launch.sh", f"{SCRIPTS}/demo_load.sh",
    f"{SCRIPTS}/readiness.sh", f"{SCRIPTS}/stages", f"{SCRIPTS}/inputs",
    f"{SCRIPTS}/run_p2.sh", f"{SCRIPTS}/launch_p2.sh", f"{SCRIPTS}/lib_p2.sh",
    f"{SCRIPTS}/lib_p2_runs.sh", f"{SCRIPTS}/stages_p2", f"{SCRIPTS}/inputs_p2",
    "pyproject.toml", "uv.lock",
)  # fmt: skip
#: PREREG_P2 names the code commit it was written against, on a line like this
NAMED_HEAD_PATTERN = re.compile(r"^P2 code commit:\s*`?([0-9a-f]{40})`?\s*$", re.MULTILINE)
#: Between the named commit and HEAD only documents and the pre-registration folder may change.
ALLOWED_CHANGE_PREFIXES = ("docs/", f"{SCRIPTS}/prereg/")
#: The scope statement PREREG_P2 must carry (design §2.3), compared with whitespace collapsed.
SCOPE_SENTENCE = (
    "Of the P2 registered in PREREG A line 31 (X1/X2 on the ladder and E1-E4 on the identity "
    "arm), only the identity arm (E1-E4) runs in this stage. The ladder (X1/X2) is deferred to "
    "a later stage P2L with its own pre-registration addendum, its own freeze E12 and its own "
    "hash D12. No X1/X2 verdict is reported from this stage."
)
MIN_FREE_BYTES = 2 * 2**30  # P2 writes a few hundred MB (design §6, P2F step 1)


class ReadinessFacts(BaseModel):
    """What the readiness rules look at: text and git facts, gathered by the caller."""

    model_config = ConfigDict(frozen=True)

    prereg_text: str
    #: `git status --porcelain` of PREREG_P2.md and plan_p2.json: empty when both are committed
    prereg_porcelain: str
    head: str
    #: files changed between the commit PREREG_P2 names and HEAD
    changed_since_named: tuple[str, ...]
    end_done: bool
    #: the text of `SMOKE_P2_PASSED`, or None when the file is missing
    smoke_recorded: str | None
    #: files under `P2_FROZEN_PATHS` changed between the smoke's commit and HEAD
    changed_since_smoke: tuple[str, ...]
    free_bytes: int


def _norm(text: str) -> str:
    return " ".join(text.replace("\u2013", "-").split())


def named_head(prereg_text: str) -> str | None:
    """The code commit PREREG_P2 names, or None."""
    match = NAMED_HEAD_PATTERN.search(prereg_text)
    return match.group(1) if match else None


def _prereg_problems(facts: ReadinessFacts) -> list[str]:
    problems = []
    if "<<FILL" in facts.prereg_text:
        problems.append("PREREG_P2.md still holds a <<FILL marker")
    if _norm(SCOPE_SENTENCE) not in _norm(facts.prereg_text):
        problems.append("PREREG_P2.md lacks the scope sentence of design §2.3")
    if facts.prereg_porcelain.strip():
        first = facts.prereg_porcelain.strip().splitlines()[0]
        problems.append(f"PREREG_P2.md or plan_p2.json is not committed: {first}")
    return problems


def _head_problems(facts: ReadinessFacts) -> list[str]:
    named = named_head(facts.prereg_text)
    if named is None:
        return ["PREREG_P2.md has no 'P2 code commit: <40 hex>' line"]
    if named == facts.head:
        return []
    stray = [p for p in facts.changed_since_named if not p.startswith(ALLOWED_CHANGE_PREFIXES)]
    if stray:
        return [f"expected only docs/ and prereg/ to change since {named[:10]}, found {stray[:3]}"]
    return []


def _smoke_problems(facts: ReadinessFacts) -> list[str]:
    if facts.smoke_recorded is None:
        return ["SMOKE_P2_PASSED is missing: run `run_p2.sh --smoke` first"]
    if facts.smoke_recorded.strip() != facts.head and facts.changed_since_smoke:
        return [
            f"SMOKE_P2_PASSED is stale: changed since the smoke: {facts.changed_since_smoke[:3]}"
        ]
    return []


def readiness_problems(facts: ReadinessFacts) -> list[str]:
    """Every readiness rule that fails; an empty list means ready."""
    problems = [*_prereg_problems(facts), *_head_problems(facts)]
    if not facts.end_done:
        problems.append("state/END.done is missing: P1 is not closed")
    problems += _smoke_problems(facts)
    if facts.free_bytes < MIN_FREE_BYTES:
        problems.append(
            f"expected at least {MIN_FREE_BYTES // 2**30} GB free, found "
            f"{facts.free_bytes / 2**30:.1f} GB"
        )
    return problems


def require_ready(facts: ReadinessFacts) -> None:
    """Raise if any readiness rule fails.

    Raises:
        FreezeRefused: naming every failed rule.
    """
    problems = readiness_problems(facts)
    if problems:
        raise FreezeRefused("expected P2 to be ready, found: " + "; ".join(problems))


def _require_absent(paths: Sequence[Path]) -> None:
    existing = [p for p in paths if p.exists()]
    if existing:
        raise FileExistsError(f"expected a freeze to be written once, found {existing[0]}")


def write_freeze(prereg: Path, freeze_id: str, head: str, frozen_files: Iterable[Path]) -> int:
    """Write `<freeze_id>.commit` and `<freeze_id>.sha256` once; return the number of files hashed.

    Raises:
        FileExistsError: either file exists (nothing is written then).
    """
    commit, hashes = prereg / f"{freeze_id}.commit", prereg / f"{freeze_id}.sha256"
    _require_absent([commit, hashes])
    with commit.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(head + "\n")
    return write_hash_file(hashes, frozen_files)
