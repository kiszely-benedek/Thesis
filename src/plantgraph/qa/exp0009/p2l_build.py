"""Building one ladder plant and checking it (stage P2LB).

A copy of `build.build_a` that takes a `LadderRung22` instead of a `PlantSpec22`: a ladder plant
has only the A corpus (no B twin, no valve positions) and its size is a rung, not a scale band.
The gates are the P1 ones, plus `g0k_ladder`, which compares the built plant with the plan.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from plantgraph.benchmark.v2.config_v22 import GeneratorConfigV22
from plantgraph.benchmark.v2.generate import generate_plant_v2
from plantgraph.benchmark.v2.planner import plan_plant
from plantgraph.benchmark.v2.validation_v22 import validate_plant_graph_v22
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.models import IngestResult
from plantgraph.ingest.pipeline import run_synthetic
from plantgraph.ingest.seed_plan import SeedPlan, require_drawn_test_seed
from plantgraph.qa.exp0009 import gates
from plantgraph.qa.exp0009.build import INGEST_FILE, RULES_FILE
from plantgraph.qa.exp0009.gates import GateResult
from plantgraph.qa.exp0009.p2l_plan import LadderRung22

GATES_FILE = "gates.json"


class RungGates(BaseModel):
    """`gates.json`: every build gate's outcome for one rung."""

    model_config = ConfigDict(frozen=True)

    corpus_id: str
    results: tuple[GateResult, ...]

    @property
    def passed(self) -> bool:
        """True when every gate passed."""
        return all(result.passed for result in self.results)

    def failures(self) -> list[str]:
        """`gate: detail` of each failed gate."""
        return [f"{r.gate}: {r.detail}" for r in self.results if not r.passed]


def build_rung(rung: LadderRung22, ladder_root: Path, seeds: SeedPlan | None) -> RungGates:
    """Generate the rung's plant under `<ladder_root>/corpora/<id>/` and run every build gate.

    Writes `ingest.json`, `rules.json` and `gates.json`. A failed gate is recorded in
    `gates.json`, not raised; the caller decides what a failure means.

    Raises:
        FileExistsError: the rung's folder exists (a plant is built once).
        ValueError: a retired or undrawn test seed, or the round trip (gate G1) failed.
    """
    out_dir = ladder_root / "corpora" / rung.corpus_id
    if out_dir.exists():
        raise FileExistsError(f"expected no folder for {rung.corpus_id}, found {out_dir}")
    _generate(rung, out_dir, seeds)
    results = _run_gates(rung, out_dir)
    record = RungGates(corpus_id=rung.corpus_id, results=results)
    (out_dir / GATES_FILE).write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return record


def _generate(rung: LadderRung22, out_dir: Path, seeds: SeedPlan | None) -> IngestResult:
    from plantgraph.ingest.__main__ import _write_result  # the frozen writer, not a copy

    require_drawn_test_seed(rung.seed, seeds)  # EXP-0009's seeds, never EXP-0008's default path
    result = run_synthetic(
        corpus_id=rung.corpus_id,
        generator_config=rung.generator_config(),
        split_config=HeadlinePresetV22().split_config(rung.seed),
        check=True,
        settings=None,
        store_profile="both",  # the ingest CLI's default, which EXP-0008's build used
    )
    if result.gate_equal is False:
        raise ValueError(f"expected the round trip to reproduce {rung.corpus_id}, it did not")
    _write_result(result, out_dir)
    return result


def _run_gates(rung: LadderRung22, out_dir: Path) -> tuple[GateResult, ...]:
    ingest = out_dir / INGEST_FILE
    return (
        gates.g0c_rules(out_dir / RULES_FILE),
        g0c_validation_of(rung.generator_config()),
        gates.g0g(ingest, rung.corpus_id),
        g0k_ladder(rung, ingest),
        gates.line_view(rung.corpus_id, ingest),
    )


def g0c_validation_of(config: GeneratorConfigV22) -> GateResult:
    """The frozen schema validator, less the tags untagged documents leave off, finds nothing.

    A copy of `gates.g0c_validation`, which reads a `PlantSpec22` where a rung has none.
    """
    generated = generate_plant_v2(config)
    plant, _conversion = generated.graph()
    violations = validate_plant_graph_v22(plant, generated.record)  # type: ignore[arg-type]
    problems = [f"{len(violations)} schema violation(s)"] if violations else []
    return GateResult(
        gate="G0c-validation", passed=not problems, detail="; ".join(problems) or "ok"
    )


def g0k_ladder(rung: LadderRung22, ingest_json: Path) -> GateResult:
    """The built plant's flags and sheet counts equal the plan's (no band: the ladder has none).

    Everything is read back from the corpus's own `ingest.json`: the flags and the process-sheet
    count from the generator config it recorded (replanned, so a flag the generator ignored would
    show), the total from its sheet count.
    """
    record = json.loads(ingest_json.read_text(encoding="utf-8"))
    recorded = GeneratorConfigV22.model_validate(record["config"]["generator"])
    replanned = plan_plant(recorded)
    built_flags = tuple(d.manual_valves_untagged for d in replanned.documents)
    built_sheets = int(record["counts"]["n_sheets"])
    problems: list[str] = []
    if built_flags != rung.document_untagged:
        problems.append(
            f"built document flags {built_flags} differ from the plan's {rung.document_untagged}"
        )
    if built_sheets != rung.predicted_sheets:
        problems.append(f"built {built_sheets} sheets, plan predicted {rung.predicted_sheets}")
    if replanned.process_sheet_count != rung.predicted_process_sheets:
        problems.append(
            f"built {replanned.process_sheet_count} process sheets, "
            f"plan predicted {rung.predicted_process_sheets}"
        )
    return GateResult(gate="G0k-ladder", passed=not problems, detail="; ".join(problems) or "ok")
