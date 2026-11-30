"""What stage P2L builds: the four ladder plants, fixed once in `prereg/plan_p2l.json`.

The **ladder** is one plant family grown in size (2, 4, 10 and 30 sheets) so that one question can
be asked at every size: how does each way of answering change as the drawings grow? A **sheet** is
one drawing page. Every v2.2 plant also has a utility network sheet, so the smallest rung is one
process drawing plus its network drawing, 2 sheets in all (design `exp0009-p2l-ladder.md`, R1).

A **document** is a group of sheets drawn by one engineering team; a team may leave the tags off
its manual valves. On the ladder every document is untagged, so size is the only thing that varies
between rungs (R3).
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from plantgraph.benchmark.v2.config_v22 import GeneratorConfigV22
from plantgraph.benchmark.v2.planner import PlantPlanV2, plan_plant
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.seed_plan import SeedPlan, load_seed_plan
from plantgraph.qa.exp0009.plan import GENERATION, SCALES, Exp0009Plan, Role

PLAN_P2L_FILE = "plan_p2l.json"
#: the ladder's nominal sheet counts (EXP-0008 PREREG A: 1, 3, 10, 30) and their ids
NOMINAL_RUNGS: tuple[Literal[1, 3, 10, 30], ...] = (1, 3, 10, 30)
#: ContextRAG prompts of the 30-sheet rung would pass the price step, so it is not run there (R9)
CONTEXTRAG_MAX_NOMINAL = 10

Rule = Literal["one_process_sheet", "fewest_units_reaching"]


class LadderRung22(BaseModel):
    """One ladder plant: its id, seed, size and what the plan predicts it will look like."""

    model_config = ConfigDict(frozen=True)

    corpus_id: str  # H1g22 ...
    nominal_sheets: Literal[1, 3, 10, 30]  # the registered rung (ADR-0054)
    seed: int
    rule: Rule
    n_units: int
    predicted_sheets: int  # process + network sheets
    predicted_process_sheets: int
    document_untagged: tuple[bool, ...]  # one flag per document, all True (R3)
    contextrag: bool  # True on the first three rungs (R9)

    def generator_config(self) -> GeneratorConfigV22:
        """The v2.2 config of this rung, its documents' tagging fixed by `document_untagged`."""
        config = HeadlinePresetV22().generator_config(self.n_units, self.seed)
        knobs = config.handbook.model_copy(update={"document_untagged": self.document_untagged})
        return config.model_copy(update={"handbook": knobs})


class P2LPlan(BaseModel):
    """`plan_p2l.json`: the ladder rungs and the hashes of everything they were computed from."""

    model_config = ConfigDict(frozen=True)

    rungs: tuple[LadderRung22, ...]  # ascending
    #: the one-sheet candidates scanned up to the chosen one, in order
    h1_candidates_tried: tuple[int, ...]
    #: the first sealed plant of each scale, whose ContextRAG prompt size X5 reads (R11)
    wall_plants: tuple[str, str]
    seeds_sha256: str
    plan_sha256: str

    def rung(self, corpus_id: str) -> LadderRung22:
        """The rung with this id.

        Raises:
            ValueError: no such rung in the plan.
        """
        for rung in self.rungs:
            if rung.corpus_id == corpus_id:
                return rung
        raise ValueError(
            f"expected one of {[r.corpus_id for r in self.rungs]}, found {corpus_id!r}"
        )


# ---- planning one size ------------------------------------------------------------------------


def untagged_config(n_units: int, seed: int) -> GeneratorConfigV22:
    """The config of an `n_units` plant with every document forced untagged.

    The number of documents is only known once the plant is planned, so it is planned twice: once
    to count the documents, once with the flags set.
    """
    base = HeadlinePresetV22().generator_config(n_units, seed)
    n_documents = len(plan_plant(base).documents)
    knobs = base.handbook.model_copy(update={"document_untagged": (True,) * n_documents})
    return base.model_copy(update={"handbook": knobs})


def _plan_of(n_units: int, seed: int) -> PlantPlanV2:
    return plan_plant(untagged_config(n_units, seed))


def h1_seed(candidates: Sequence[int]) -> int:
    """The first candidate whose one-unit plan has exactly one process sheet (R1).

    Raises:
        ValueError: the list is empty, or no candidate qualifies.
    """
    for seed in candidates:
        if _plan_of(1, seed).process_sheet_count == 1:
            return seed
    raise ValueError(
        f"expected one of the seeds {list(candidates)} to plan one process sheet, found none"
    )


def fewest_units_reaching(target: int, seed: int) -> int:
    """The fewest units whose plant has at least `target` sheets in total (R2).

    Sheet totals never fall as units are added and each unit adds at least one sheet, so a scan
    from one unit finds the answer within `target` steps.

    Raises:
        ValueError: `target` is below 1, or is not reached within `target` units.
    """
    if target < 1:
        raise ValueError(f"expected a target of at least 1 sheet, found {target}")
    for n_units in range(1, target + 1):
        if _plan_of(n_units, seed).sheet_count >= target:
            return n_units
    raise ValueError(f"expected {target} sheets within {target} units for seed {seed}, found fewer")


def make_rung(
    corpus_id: str, nominal: Literal[1, 3, 10, 30], seed: int, rule: Rule, n_units: int
) -> LadderRung22:
    """A rung whose predicted sizes and flags come from planning `n_units` units on `seed`."""
    config = untagged_config(n_units, seed)
    plan = plan_plant(config)
    flags = config.handbook.document_untagged
    if flags is None:
        raise ValueError(f"expected forced document flags on {corpus_id}, found none")
    return LadderRung22(
        corpus_id=corpus_id,
        nominal_sheets=nominal,
        seed=seed,
        rule=rule,
        n_units=n_units,
        predicted_sheets=plan.sheet_count,
        predicted_process_sheets=plan.process_sheet_count,
        document_untagged=flags,
        contextrag=nominal <= CONTEXTRAG_MAX_NOMINAL,
    )


def rung_id(nominal: int) -> str:
    """`H1g22`, `H3g22`, `H10g22`, `H30g22`."""
    return f"H{nominal}{GENERATION}"


# ---- the whole plan ---------------------------------------------------------------------------


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wall_plants(plan: Exp0009Plan) -> tuple[str, str]:
    """The first sealed plant of each scale, in `plan.json` order."""
    first = [plan.of_role(Role.SEALED, scale)[0].plant_id for scale in SCALES]
    return (first[0], first[1])


def build_p2l_plan(seeds_path: Path, plan_path: Path) -> P2LPlan:
    """Compute the ladder plan from `prereg/seeds.json` and `prereg/plan.json`.

    Raises:
        ValueError: the seed file is missing, or a rule finds no plant.
    """
    seeds: SeedPlan | None = load_seed_plan(seeds_path)
    if seeds is None:
        raise ValueError(f"expected a seed plan at {seeds_path}, found none")
    plan = Exp0009Plan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    chosen = h1_seed(seeds.single_sheet_candidates)
    tried = seeds.single_sheet_candidates[: seeds.single_sheet_candidates.index(chosen) + 1]
    h1 = make_rung(rung_id(1), 1, chosen, "one_process_sheet", 1)
    upper = tuple(_fewest_units_rung(nominal, seeds.ladder_seed) for nominal in NOMINAL_RUNGS[1:])
    return P2LPlan(
        rungs=(h1, *upper),
        h1_candidates_tried=tuple(tried),
        wall_plants=_wall_plants(plan),
        seeds_sha256=_sha256(seeds_path),
        plan_sha256=_sha256(plan_path),
    )


def _fewest_units_rung(nominal: Literal[1, 3, 10, 30], seed: int) -> LadderRung22:
    n_units = fewest_units_reaching(nominal, seed)
    return make_rung(rung_id(nominal), nominal, seed, "fewest_units_reaching", n_units)


# ---- the file ---------------------------------------------------------------------------------


def plan_text(plan: P2LPlan) -> str:
    """The plan's file text: indented JSON with a final newline."""
    return plan.model_dump_json(indent=2) + "\n"


def write_p2l_plan(path: Path, plan: P2LPlan) -> None:
    """Write the plan once.

    Raises:
        FileExistsError: `path` exists (the plan is a pre-registered input, never replaced).
    """
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(plan_text(plan))


def check_p2l_plan(path: Path, recomputed: P2LPlan) -> None:
    """The file at `path` equals the recomputed plan byte for byte.

    Raises:
        ValueError: the bytes differ.
    """
    if path.read_bytes() != plan_text(recomputed).encode("utf-8"):
        raise ValueError(
            f"expected {path} to equal the plan recomputed from its inputs, found a difference"
        )


def read_p2l_plan(path: Path) -> P2LPlan:
    """Read `plan_p2l.json`."""
    return P2LPlan.model_validate_json(path.read_text(encoding="utf-8"))
