"""Stage P2L's freeze (E12, P2L.sha256, D12) and its readiness rules (design section 6, P2LF).

**Freeze** means: from this point nothing that decides what a paid run does may change. P2LF proves
it by hashing every such file before the first paid call. As in `p2_freeze`, the git and file facts
arrive as plain values (`ReadinessFacts`), so each rule is a function a test runs without a
repository. The writers are `p2_freeze.write_freeze` and EXP-0008's `write_hash_file`.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.qa.exp0008.freeze import FreezeRefused, write_hash_file
from plantgraph.qa.exp0009 import p2_freeze
from plantgraph.qa.exp0009.p2_freeze import SCRIPTS
from plantgraph.qa.exp0009.p2l_money import P2L_LEDGER_CAP_USD

FREEZE_ID = "E12"
PREREG_FILE, PLAN_FILE = "PREREG_P2L.md", "plan_p2l.json"
PLAN_HASH_FILE, D12_FILE = "P2L.sha256", "D12.sha256"
#: P2's frozen paths plus P2L's own scripts, inputs and figure script
P2L_FROZEN_PATHS = (
    *p2_freeze.P2_FROZEN_PATHS,
    f"{SCRIPTS}/run_p2l.sh", f"{SCRIPTS}/launch_p2l.sh", f"{SCRIPTS}/lib_p2l.sh",
    f"{SCRIPTS}/lib_p2l_runs.sh", f"{SCRIPTS}/stages_p2l", f"{SCRIPTS}/inputs_p2l",
    f"{SCRIPTS}/p2l_figure.py",
)  # fmt: skip
#: the older freezes that must keep verifying (design section 6, require_frozen_p2l)
OLDER_HASH_FILES = ("E10.sha256", "E11.sha256", "P2.sha256")
#: PREREG_P2L names the code commit it was written against, on a line like this
NAMED_HEAD_PATTERN = re.compile(r"^P2L code commit:\s*`?([0-9a-f]{40})`?\s*$", re.MULTILINE)
#: The scope statement PREREG_P2L must carry (design section 2.4), compared whitespace-collapsed.
P2L_SCOPE_SENTENCE = (
    "This stage P2L runs the ladder half (X1/X2) of the P2 registered in PREREG A line 31, which "
    "PREREG_P2 deferred. It is registered after the P2 identity results were known and before any "
    "ladder plant, ladder question or ladder run exists. The identity arm (E1-E4) is neither "
    "re-run nor re-judged here."
)


class ReadinessFacts(BaseModel):
    """What the readiness rules look at: text, git and ledger facts, gathered by the caller."""

    model_config = ConfigDict(frozen=True)

    prereg_text: str
    #: `git status --porcelain` of PREREG_P2L.md and plan_p2l.json: empty when both are committed
    prereg_porcelain: str
    head: str
    #: files changed between the commit PREREG_P2L names and HEAD
    changed_since_named: tuple[str, ...]
    #: whether `state/P2END.done` exists, so P2 is closed
    p2_closed: bool
    #: the text of `SMOKE_P2L_PASSED`, or None when the file is missing
    smoke_recorded: str | None
    #: files under `P2L_FROZEN_PATHS` changed between the smoke's commit and HEAD
    changed_since_smoke: tuple[str, ...]
    free_bytes: int
    #: what the registered root runs ledger has left, in dollars
    runs_left_usd: float
    #: the older hash files (E10, E11, P2) that no longer verify
    failed_hash_files: tuple[str, ...]


def _norm(text: str) -> str:
    """Collapse whitespace and fold the en dash, so a wrapped line still matches."""
    return " ".join(text.replace("–", "-").split())


def named_head(prereg_text: str) -> str | None:
    """The code commit PREREG_P2L names, or None."""
    match = NAMED_HEAD_PATTERN.search(prereg_text)
    return match.group(1) if match else None


def _prereg_problems(facts: ReadinessFacts) -> list[str]:
    problems = []
    if "<<FILL" in facts.prereg_text:
        problems.append(f"{PREREG_FILE} still holds a <<FILL marker")
    if _norm(P2L_SCOPE_SENTENCE) not in _norm(facts.prereg_text):
        problems.append(f"{PREREG_FILE} lacks the scope sentence of design section 2.4")
    if facts.prereg_porcelain.strip():
        first = facts.prereg_porcelain.strip().splitlines()[0]
        problems.append(f"{PREREG_FILE} or {PLAN_FILE} is not committed: {first}")
    return problems


def _head_problems(facts: ReadinessFacts) -> list[str]:
    named = named_head(facts.prereg_text)
    if named is None:
        return [f"{PREREG_FILE} has no 'P2L code commit: <40 hex>' line"]
    if named == facts.head:
        return []
    allowed = p2_freeze.ALLOWED_CHANGE_PREFIXES
    stray = [p for p in facts.changed_since_named if not p.startswith(allowed)]
    if stray:
        return [f"expected only docs/ and prereg/ to change since {named[:10]}, found {stray[:3]}"]
    return []


def _smoke_problems(facts: ReadinessFacts) -> list[str]:
    if facts.smoke_recorded is None:
        return ["SMOKE_P2L_PASSED is missing: run `run_p2l.sh --smoke` first"]
    if facts.smoke_recorded.strip() != facts.head and facts.changed_since_smoke:
        return [
            f"SMOKE_P2L_PASSED is stale: changed since the smoke: {facts.changed_since_smoke[:3]}"
        ]
    return []


def _environment_problems(facts: ReadinessFacts) -> list[str]:
    problems = []
    if not facts.p2_closed:
        problems.append("state/P2END.done is missing: P2 is not closed")
    if facts.free_bytes < p2_freeze.MIN_FREE_BYTES:
        problems.append(
            f"expected at least {p2_freeze.MIN_FREE_BYTES // 2**30} GB free, found "
            f"{facts.free_bytes / 2**30:.1f} GB"
        )
    if facts.runs_left_usd < P2L_LEDGER_CAP_USD:
        problems.append(
            f"expected the root runs ledger to leave at least ${P2L_LEDGER_CAP_USD:.2f}, "
            f"found ${facts.runs_left_usd:.4f}"
        )
    if facts.failed_hash_files:
        problems.append(f"expected {list(OLDER_HASH_FILES)} to verify, failed: "
                        + ", ".join(facts.failed_hash_files))  # fmt: skip
    return problems


def readiness_problems(facts: ReadinessFacts) -> list[str]:
    """Every readiness rule that fails; an empty list means ready."""
    return [
        *_prereg_problems(facts),
        *_head_problems(facts),
        *_smoke_problems(facts),
        *_environment_problems(facts),
    ]


def require_ready(facts: ReadinessFacts) -> None:
    """Raise if any readiness rule fails.

    Raises:
        FreezeRefused: naming every failed rule.
    """
    problems = readiness_problems(facts)
    if problems:
        raise FreezeRefused("expected P2L to be ready, found: " + "; ".join(problems))


# ---- verifying the older freezes --------------------------------------------------------------


def hash_file_verifies(hash_file: Path, repo_root: Path) -> bool:
    """Every `<sha256> *<path>` line of `hash_file` matches the file at `repo_root/<path>`.

    This is `sha256sum -c`, so the freeze can be checked from Python. A missing file fails.
    """
    for line in hash_file.read_text(encoding="utf-8").splitlines():
        expected, _, name = line.partition(" *")
        target = repo_root / name
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            return False
    return True


def failed_hash_files(prereg: Path, repo_root: Path) -> tuple[str, ...]:
    """The names of E10, E11 and P2 hash files that do not verify (a missing file counts)."""
    return tuple(
        name
        for name in OLDER_HASH_FILES
        if not (prereg / name).is_file() or not hash_file_verifies(prereg / name, repo_root)
    )


# ---- the freeze files -------------------------------------------------------------------------


def p2l_hash_files(root: Path) -> list[Path]:
    """What `P2L.sha256` covers: the pre-registration, the plan, the inputs, the older freezes."""
    prereg = root / "prereg"
    names = (PREREG_FILE, PLAN_FILE, "seeds.json", "plan.json", "PREREG.sha256",
             "E10.sha256", "E11.sha256", "D11.sha256", "P2.sha256")  # fmt: skip
    return [*(prereg / name for name in names), root / "D10.sha256"]


def d12_files(root: Path, rung_ids: Sequence[str]) -> list[Path]:
    """The built ladder inputs: each rung's corpus files and questions, prompt sizes, estimate."""
    ladder = root / "p2l" / "ladder"
    files: list[Path] = []
    for rung_id in rung_ids:
        corpus = ladder / "corpora" / rung_id
        files += [corpus / "ingest.json", corpus / "rules.json", corpus / "gates.json"]
        files.append(ladder / "questions" / rung_id / "questions.jsonl")
    files += [ladder / "prompt_size.json", root / "p2l" / "walls" / "prompt_size.json"]
    files.append(root / "p2l" / "estimate.json")
    return files


def require_present(files: Sequence[Path]) -> None:
    """Raise `FileNotFoundError` naming the missing files, so a hash never fails halfway."""
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise FileNotFoundError(f"expected every file to hash to exist, missing {missing[:3]}")


def write_p2l_freeze(
    root: Path, head: str, frozen_files: Sequence[Path], hashed_files: Sequence[Path]
) -> tuple[int, int]:
    """Write `E12.commit`, `E12.sha256` and `P2L.sha256`, each once; return the two file counts.

    Raises:
        FileExistsError: any of the three exists (nothing is written then).
        FileNotFoundError: a file to hash is missing.
    """
    prereg = root / "prereg"
    names = (f"{FREEZE_ID}.commit", f"{FREEZE_ID}.sha256", PLAN_HASH_FILE)
    existing = [n for n in names if (prereg / n).exists()]
    if existing:
        raise FileExistsError(f"expected a freeze to be written once, found {existing[0]}")
    require_present([*frozen_files, *hashed_files])
    n_frozen = p2_freeze.write_freeze(prereg, FREEZE_ID, head, frozen_files)
    return n_frozen, write_hash_file(prereg / PLAN_HASH_FILE, hashed_files)
