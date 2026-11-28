"""What stage P2 builds: the five identity corpora, fixed once in `prereg/plan_p2.json`.

The **identity arm** tests whether the system still answers when the same equipment is written
differently on different sheets (a pump `P-101A` on one drawing, `P101A` on another). Each
**V corpus** (`H1000g22p1V`) is a sealed 1,000-sheet plant with the tags of some of its
cross-sheet references re-written; it keeps the plant's seed and size, so nothing is drawn anew.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.benchmark.tag_variants import Family
from plantgraph.ingest.seed_plan import load_seed_plan
from plantgraph.qa.exp0009.identity_source import headline_count
from plantgraph.qa.exp0009.plan import Exp0009Plan, PlantSpec22, Role

PLAN_P2_FILE = "plan_p2.json"
V_SUFFIX = "V"  # EXP-0004: format and naming variants
#: the preset duplication rate: how many reference tags are re-written (design §3.1)
DUPLICATION_RATE = 0.25
FAMILIES: tuple[Family, ...] = ("format", "naming")
SCALE = 1000


class IdentitySpec22(BaseModel):
    """One V corpus and the sealed plant it is made from."""

    model_config = ConfigDict(frozen=True)

    v_id: str
    plant_id: str
    seed: int
    n_units: int
    families: tuple[Family, ...] = FAMILIES
    duplication_rate: float = DUPLICATION_RATE


class P2Plan(BaseModel):
    """`plan_p2.json`: the V corpora and the hashes of everything they were computed from."""

    model_config = ConfigDict(frozen=True)

    identity: tuple[IdentitySpec22, ...]
    seeds_sha256: str
    plan_sha256: str
    taus_sha256: str
    headline_n: int

    def spec_of(self, v_id: str) -> IdentitySpec22:
        """The spec of one V corpus.

        Raises:
            ValueError: no such V corpus in the plan.
        """
        for spec in self.identity:
            if spec.v_id == v_id:
                return spec
        raise ValueError(f"expected one of {[s.v_id for s in self.identity]}, found {v_id!r}")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _identity_spec(plant: PlantSpec22, sealed_seed: int) -> IdentitySpec22:
    if plant.seed != sealed_seed:
        raise ValueError(
            f"expected plan.json's seed for {plant.plant_id} to be seeds.json's {sealed_seed}, "
            f"found {plant.seed}"
        )
    return IdentitySpec22(
        v_id=plant.plant_id + V_SUFFIX,
        plant_id=plant.plant_id,
        seed=plant.seed,
        n_units=plant.n_units,
    )


def _common_headline_n(root: Path, plants: list[PlantSpec22]) -> int:
    counts = {p.plant_id: headline_count(root, p.plant_id) for p in plants}
    if len(set(counts.values())) != 1:
        raise ValueError(f"expected one headline count on every plant, found {counts}")
    return next(iter(counts.values()))


def build_p2_plan(root: Path, taus: Path) -> P2Plan:
    """Compute the plan from `prereg/seeds.json`, `prereg/plan.json`, `taus` and the A2 files.

    Args:
        root: the EXP-0009 folder (`data/runs/exp0009`).
        taus: the copy of EXP-0008's `taus.json` the resolver deciders use.

    Raises:
        ValueError: a plant's seed differs between `plan.json` and `seeds.json`, or the plants
            disagree on the headline count.
    """
    seeds_path, plan_path = root / "prereg" / "seeds.json", root / "prereg" / "plan.json"
    seed_plan = load_seed_plan(seeds_path)
    if seed_plan is None:
        raise ValueError(f"expected a seed plan at {seeds_path}, found none")
    plan = Exp0009Plan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    plants = plan.of_role(Role.SEALED, SCALE)
    sealed_seeds = seed_plan.sealed[SCALE]
    return P2Plan(
        identity=tuple(_identity_spec(p, s) for p, s in zip(plants, sealed_seeds, strict=True)),
        seeds_sha256=_sha256(seeds_path),
        plan_sha256=_sha256(plan_path),
        taus_sha256=_sha256(taus),
        headline_n=_common_headline_n(root, plants),
    )


def plan_text(plan: P2Plan) -> str:
    """The plan's file text: indented JSON with a final newline."""
    return plan.model_dump_json(indent=2) + "\n"


def write_p2_plan(path: Path, plan: P2Plan) -> None:
    """Write the plan once.

    Raises:
        FileExistsError: `path` exists (the plan is a pre-registered input, never replaced).
    """
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(plan_text(plan))


def check_p2_plan(path: Path, recomputed: P2Plan) -> None:
    """The file at `path` equals the recomputed plan byte for byte.

    Raises:
        ValueError: the bytes differ.
    """
    if path.read_bytes() != plan_text(recomputed).encode("utf-8"):
        raise ValueError(
            f"expected {path} to equal the plan recomputed from its inputs, found a difference"
        )


def read_p2_plan(path: Path) -> P2Plan:
    """Read `plan_p2.json`."""
    return P2Plan.model_validate_json(path.read_text(encoding="utf-8"))
