"""Stand-ins that let `run_p2l.sh --smoke` run stage P2L on tiny plants through the real functions.

The smoke runs in a temporary folder with no Neo4j, no network and no paid call. The real
`p2l-plan` needs the real seed plan and builds plants of 2 to 30 sheets, which would make a smoke
slow, so `plan` writes a plan of the same four rung ids on tiny plants with dev-range seeds (a seed
below 5000 is never looked up in the drawn seed plan). Everything else is the real code.

    python -m plantgraph.qa.exp0009.p2l_smoke prepare --root <smoke folder>
    python -m plantgraph.qa.exp0009.p2l_smoke plan    --root <smoke folder>
    python -m plantgraph.qa.exp0009.p2l_smoke walls   --root <smoke folder>
"""

from __future__ import annotations

import argparse
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from plantgraph.ingest.seed_plan import load_seed_plan
from plantgraph.qa.exp0009 import p2l_build, p2l_freeze
from plantgraph.qa.exp0009.p2l_plan import (
    PLAN_P2L_FILE,
    LadderRung22,
    P2LPlan,
    Rule,
    build_p2l_plan,
    make_rung,
    write_p2l_plan,
)

REAL_ROOT = Path("data/runs/exp0009")
#: the real `prereg/` files a smoke folder gets as they are: all verify against the repository
PREREG_COPIES = (
    "seeds.json", "plan.json", "PREREG.sha256",
    "E10.sha256", "E11.sha256", "D11.sha256", "P2.sha256",
)  # fmt: skip

Nominal = Literal[1, 3, 10, 30]
#: (rung id, nominal sheets, dev seed, rule, units): at most 4 sheets each, 2 / 3 / 4 / 4
SMOKE_RUNGS: tuple[tuple[str, Nominal, int, Rule, int], ...] = (
    ("H1g22", 1, 22, "one_process_sheet", 1),
    ("H3g22", 3, 1, "fewest_units_reaching", 2),
    ("H10g22", 10, 22, "fewest_units_reaching", 2),
    ("H30g22", 30, 31, "fewest_units_reaching", 2),
)


def prepare(root: Path, real_root: Path = REAL_ROOT) -> None:
    """Fill a smoke folder for P2LF: the real hash files, a stand-in PREREG_P2L, P2 closed."""
    prereg = root / "prereg"
    prereg.mkdir(parents=True, exist_ok=True)
    for name in PREREG_COPIES:
        shutil.copyfile(real_root / "prereg" / name, prereg / name)
    shutil.copyfile(real_root / "D10.sha256", root / "D10.sha256")
    shutil.copytree(real_root / "inputs_p2l", root / "inputs_p2l", dirs_exist_ok=True)
    text = f"# PREREG_P2L (smoke stand-in)\n\n{p2l_freeze.P2L_SCOPE_SENTENCE}\n"
    (prereg / p2l_freeze.PREREG_FILE).write_text(text, encoding="utf-8")
    (root / "state").mkdir(exist_ok=True)
    (root / "state" / "P2END.done").write_text("smoke: P2 is closed\n", encoding="utf-8")


def smoke_plan(prereg: Path) -> P2LPlan:
    """The real plan's wall plants and hashes (from the copied inputs) around four tiny rungs."""
    real = build_p2l_plan(prereg / "seeds.json", prereg / "plan.json")
    rungs = tuple(make_rung(*spec) for spec in SMOKE_RUNGS)
    return real.model_copy(update={"rungs": rungs})


def write_smoke_plan(root: Path) -> Path:
    """Write the smoke's `plan_p2l.json` (never over an existing one)."""
    path = root / "prereg" / PLAN_P2L_FILE
    write_p2l_plan(path, smoke_plan(root / "prereg"))
    return path


def build_wall_stand_ins(root: Path) -> list[Path]:
    """Build two tiny corpora under the wall plants' real ids, so `prompt-size` can measure them.

    The ids are the real plan's `wall_plants` (H100g22p1, H1000g22p1); the plants are the largest
    smoke rung, which is all the smoke needs to prove the walls step runs.
    """
    plan = smoke_plan(root / "prereg")
    seeds = load_seed_plan(root / "prereg" / "seeds.json")
    largest = plan.rungs[-1]
    written = []
    for wall_id in plan.wall_plants:
        rung: LadderRung22 = largest.model_copy(update={"corpus_id": wall_id})
        gates = p2l_build.build_rung(rung, root, seeds)
        if not gates.passed:
            raise ValueError(f"expected the wall stand-in {wall_id} to pass: {gates.failures()}")
        written.append(root / "corpora" / wall_id / "ingest.json")
    return written


def main(argv: Sequence[str] | None = None) -> None:
    """Run `prepare`, `plan` (write `plan_p2l.json`) or `walls` (build the two stand-in corpora)."""
    parser = argparse.ArgumentParser(prog="plantgraph.qa.exp0009.p2l_smoke", description=__doc__)
    parser.add_argument("command", choices=["prepare", "plan", "walls"])
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "prepare":
        prepare(args.root)
    elif args.command == "plan":
        print(f"smoke plan written to {write_smoke_plan(args.root)}")
    else:
        print("\n".join(str(path) for path in build_wall_stand_ins(args.root)))


if __name__ == "__main__":
    main()
