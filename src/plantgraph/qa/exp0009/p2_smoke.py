"""Stand-ins that let `run_p2.sh --smoke` run P2 on tiny plants, through the same public functions.

The smoke runs on P1's smoke plan, whose `seeds.json` is a stub and whose question files hold about
a hundred questions, not the registered 275 (235 scope-R, 180 scored). So the real `p2-plan` (which
reads the seed plan) and `identity-source` (which requires exactly 235) cannot run there; `plan`
and `source` do the same work with the smoke's own counts. P1's smoke plants of three units have
no candidate pair, so nothing would be decided or loaded; `enlarge` gives the five 1,000-sheet
plants eight units, which leaves one or two candidate pairs on each.

    python -m plantgraph.qa.exp0009.p2_smoke enlarge --root <smoke folder>   (before P1's smoke)
    python -m plantgraph.qa.exp0009.p2_smoke plan    --root <smoke folder>
    python -m plantgraph.qa.exp0009.p2_smoke source  --root <smoke folder> --plant H1000g22p1
"""

from __future__ import annotations

import argparse
import hashlib
from collections.abc import Sequence
from pathlib import Path
from unittest.mock import patch

from plantgraph.benchmark.v2.planner import plan_plant
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.qa.exp0009 import identity_source
from plantgraph.qa.exp0009.draw import PLAN_FILE, real_document_flags
from plantgraph.qa.exp0009.p2_plan import (
    PLAN_P2_FILE,
    SCALE,
    V_SUFFIX,
    IdentitySpec22,
    P2Plan,
    write_p2_plan,
)
from plantgraph.qa.exp0009.plan import Exp0009Plan, PlantSpec22, Role

D10_FILE = "D10.sha256"
TAUS_FILE = Path("inputs_p2") / "taus.json"
#: units of a smoke plant of 1,000 sheets: three leave no candidate pair, eight leave one or two
ENLARGED_UNITS = 8


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _enlarged(plant: PlantSpec22) -> PlantSpec22:
    """The same plant with `ENLARGED_UNITS` units; its documents keep the smoke's tagging."""
    config = HeadlinePresetV22().generator_config(ENLARGED_UNITS, plant.seed)
    n_documents = len(real_document_flags(ENLARGED_UNITS, plant.seed))
    return plant.model_copy(
        update={
            "n_units": ENLARGED_UNITS,
            "predicted_sheets": plan_plant(config).sheet_count,
            "document_untagged": (plant.document_untagged[0],) * n_documents,
        }
    )


def enlarge_smoke_plan(prereg: Path) -> None:
    """Rewrite `plan.json` of P1's smoke draw so the sealed 1,000-sheet plants have candidates."""
    path = prereg / PLAN_FILE
    plan = Exp0009Plan.model_validate_json(path.read_text(encoding="utf-8"))
    plants = tuple(
        _enlarged(p) if p.role is Role.SEALED and p.scale == SCALE else p for p in plan.plants
    )
    bigger = plan.model_copy(update={"plants": plants})
    path.write_text(bigger.model_dump_json(indent=2) + "\n", encoding="utf-8")


def smoke_p2_plan(root: Path) -> P2Plan:
    """The plan of the smoke's sealed 1,000-sheet plants (`headline_n` is the smallest count)."""
    plan_path = root / "prereg" / PLAN_FILE
    plants = Exp0009Plan.model_validate_json(plan_path.read_text(encoding="utf-8")).of_role(
        Role.SEALED, SCALE
    )
    return P2Plan(
        identity=tuple(
            IdentitySpec22(
                v_id=p.plant_id + V_SUFFIX, plant_id=p.plant_id, seed=p.seed, n_units=p.n_units
            )
            for p in plants
        ),
        seeds_sha256=_sha256(root / "prereg" / "seeds.json"),
        plan_sha256=_sha256(plan_path),
        taus_sha256=_sha256(root / TAUS_FILE),
        headline_n=min(identity_source.headline_count(root, p.plant_id) for p in plants),
    )


def smoke_identity_source(root: Path, plant_id: str) -> Path:
    """`identity_source.identity_source`, expecting the smoke file's own scope-R count."""
    a2_file = root / "questions" / plant_id / identity_source.QUESTIONS_FILE
    n_scope_r = len(identity_source.scope_r_lines(a2_file))
    with patch.object(identity_source, "EXPECTED_R_COUNT", n_scope_r):
        return identity_source.identity_source(root, plant_id, root / D10_FILE)


def main(argv: Sequence[str] | None = None) -> None:
    """Run `enlarge`, `plan` (write `plan_p2.json`) or `source` (write one plant's R-only file)."""
    parser = argparse.ArgumentParser(prog="plantgraph.qa.exp0009.p2_smoke", description=__doc__)
    parser.add_argument("command", choices=["enlarge", "plan", "source"])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--plant")
    args = parser.parse_args(argv)
    if args.command == "enlarge":
        enlarge_smoke_plan(args.root / "prereg")
        return
    if args.command == "plan":
        write_p2_plan(args.root / "prereg" / PLAN_P2_FILE, smoke_p2_plan(args.root))
        print(f"smoke plan written to {args.root / 'prereg' / PLAN_P2_FILE}")
        return
    if args.plant is None:
        parser.error("source needs --plant")
    print(smoke_identity_source(args.root, args.plant))


if __name__ == "__main__":
    main()
