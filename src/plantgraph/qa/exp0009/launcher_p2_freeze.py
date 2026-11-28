"""The freeze commands of the P2 launcher: `readiness`, `freeze` and `d11` (stage P2F and P2B)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from plantgraph.qa.exp0008.freeze import write_hash_file
from plantgraph.qa.exp0009 import identity_source, p2_freeze, p2_git, p2_plan
from plantgraph.qa.exp0009 import launcher_p2_commands as base

PREREG_FILE = "PREREG_P2.md"
SMOKE_FILE = "SMOKE_P2_PASSED"
FREEZE_ID = "E11"
PLAN_HASH_FILE, D11_FILE = "P2.sha256", "D11.sha256"


def _prereg(root: Path) -> Path:
    return root / "prereg"


def gather_facts(root: Path, smoke_passed: Path) -> p2_freeze.ReadinessFacts:
    """Read the files and ask git for everything `p2_freeze.readiness_problems` looks at."""
    prereg_file = _prereg(root) / PREREG_FILE
    text = prereg_file.read_text(encoding="utf-8") if prereg_file.is_file() else ""
    named = p2_freeze.named_head(text)
    smoke = smoke_passed.read_text(encoding="utf-8").strip() if smoke_passed.is_file() else None
    return p2_freeze.ReadinessFacts(
        prereg_text=text,
        prereg_porcelain=p2_git.porcelain([str(prereg_file), str(base.plan_path(root))]),
        head=p2_git.head_commit(),
        changed_since_named=p2_git.changed_between(named, []) if named else (),
        end_done=(root / "state" / "END.done").is_file(),
        smoke_recorded=smoke,
        changed_since_smoke=(
            p2_git.changed_between(smoke, p2_freeze.P2_FROZEN_PATHS) if smoke else ()
        ),
        free_bytes=shutil.disk_usage(root).free,
    )


def cmd_readiness(args: argparse.Namespace) -> None:
    """Refuse (listing every reason) unless PREREG_P2, the code state, P1 and the disk are ready."""
    smoke = args.smoke_passed or args.root / SMOKE_FILE
    p2_freeze.require_ready(gather_facts(args.root, smoke))
    print("P2 readiness: ready")


def p2_hash_files(root: Path) -> list[Path]:
    """What `P2.sha256` covers: the pre-registration, the plan, the seeds, the taus, E10 and D10."""
    prereg = _prereg(root)
    return [
        prereg / PREREG_FILE, base.plan_path(root), prereg / "seeds.json", prereg / "plan.json",
        root / base.TAUS_FILE, prereg / "E10.sha256", root / base.D10_FILE,
    ]  # fmt: skip


def cmd_freeze(args: argparse.Namespace) -> None:
    """Write `E11.commit`, `E11.sha256` and `P2.sha256`, each once."""
    prereg = _prereg(args.root)
    if (prereg / PLAN_HASH_FILE).exists():
        raise FileExistsError(f"expected {PLAN_HASH_FILE} to be written once, found it")
    frozen = [Path(p) for p in p2_git.tracked_files(p2_freeze.P2_FROZEN_PATHS)]
    n_frozen = p2_freeze.write_freeze(prereg, FREEZE_ID, p2_git.head_commit(), frozen)
    n_plan = write_hash_file(prereg / PLAN_HASH_FILE, p2_hash_files(args.root))
    print(f"{FREEZE_ID}: {n_frozen} files; {PLAN_HASH_FILE}: {n_plan} files")


def d11_files(root: Path) -> list[Path]:
    """The built identity inputs: each V's `corpus.json` and `pairs.json`, and the source files."""
    plan = p2_plan.read_p2_plan(base.plan_path(root))
    files: list[Path] = []
    for spec in plan.identity:
        deciders = base.deciders_dir(root, spec.v_id)
        files += [deciders / "corpus.json", deciders / "pairs.json"]
        source = identity_source.identity_source_path(root, spec.plant_id)
        files += [source, source.with_name(identity_source.SPLITS_FILE)]
    return files


def cmd_d11(args: argparse.Namespace) -> None:
    """Write `D11.sha256` over the built identity inputs, once."""
    count = write_hash_file(_prereg(args.root) / D11_FILE, d11_files(args.root))
    print(f"{D11_FILE}: {count} files")
