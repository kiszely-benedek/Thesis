"""The freeze commands of the P2L launcher: `readiness`, `freeze` and `d12` (P2LF, P2LB)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from plantgraph.qa.exp0008.freeze import write_hash_file
from plantgraph.qa.exp0009 import launcher_p2l_commands as base
from plantgraph.qa.exp0009 import p2_git, p2l_freeze, p2l_money

SMOKE_FILE = "SMOKE_P2L_PASSED"
REPO_ROOT = Path()  # the launcher runs from the repository root, as P1 and P2 do


def gather_facts(root: Path, smoke_passed: Path) -> p2l_freeze.ReadinessFacts:
    """Read the files and ask git for everything `p2l_freeze.readiness_problems` looks at."""
    prereg = root / "prereg"
    prereg_file = prereg / p2l_freeze.PREREG_FILE
    text = prereg_file.read_text(encoding="utf-8") if prereg_file.is_file() else ""
    named = p2l_freeze.named_head(text)
    smoke = smoke_passed.read_text(encoding="utf-8").strip() if smoke_passed.is_file() else None
    return p2l_freeze.ReadinessFacts(
        prereg_text=text,
        prereg_porcelain=p2_git.porcelain([str(prereg_file), str(base.plan_path(root))]),
        head=p2_git.head_commit(),
        changed_since_named=p2_git.changed_between(named, []) if named else (),
        p2_closed=(root / "state" / "P2END.done").is_file(),
        smoke_recorded=smoke,
        changed_since_smoke=(
            p2_git.changed_between(smoke, p2l_freeze.P2L_FROZEN_PATHS) if smoke else ()
        ),
        free_bytes=shutil.disk_usage(root).free,
        runs_left_usd=p2l_money.runs_left_usd(root),
        failed_hash_files=p2l_freeze.failed_hash_files(prereg, REPO_ROOT),
    )


def cmd_readiness(args: argparse.Namespace) -> None:
    """Refuse (listing every reason) unless PREREG_P2L, code, P2, disk and money are ready."""
    smoke = args.smoke_passed or args.root / SMOKE_FILE
    p2l_freeze.require_ready(gather_facts(args.root, smoke))
    print("P2L readiness: ready")


def cmd_freeze(args: argparse.Namespace) -> None:
    """Write `E12.commit`, `E12.sha256` and `P2L.sha256`, each once."""
    frozen = [Path(p) for p in p2_git.tracked_files(p2l_freeze.P2L_FROZEN_PATHS)]
    hashed = p2l_freeze.p2l_hash_files(args.root)
    n_frozen, n_plan = p2l_freeze.write_p2l_freeze(args.root, p2_git.head_commit(), frozen, hashed)
    print(f"{p2l_freeze.FREEZE_ID}: {n_frozen} files; {p2l_freeze.PLAN_HASH_FILE}: {n_plan} files")


def cmd_d12(args: argparse.Namespace) -> None:
    """Write `D12.sha256` over the built ladder inputs, once."""
    ids = [rung.corpus_id for rung in base.read_plan(args.root).rungs]
    files = p2l_freeze.d12_files(args.root, ids)
    p2l_freeze.require_present(files)
    count = write_hash_file(args.root / "prereg" / p2l_freeze.D12_FILE, files)
    print(f"{p2l_freeze.D12_FILE}: {count} files")
