"""A tiny v2.2 identity corpus shared by the P2 tests (a helper, not a test module).

12 units make a 30-sheet plant (seed 1) with 9 candidate pairs, 2 of them true, and one link that
D2 accepts: small enough to build in about two seconds, big enough that every decider has work.
"""

from __future__ import annotations

import shutil
from functools import cache
from pathlib import Path
from tempfile import mkdtemp

from plantgraph.benchmark.v2.planner import plan_plant
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.pipeline import run_synthetic
from plantgraph.qa.exp0009 import identity_commands
from plantgraph.qa.exp0009.draw import real_document_flags
from plantgraph.qa.exp0009.identity_corpus import CorpusSpecV22, corpus_spec_v22
from plantgraph.qa.exp0009.p2_plan import IdentitySpec22
from plantgraph.qa.exp0009.plan import PlantSpec22, Role

REPO = Path(__file__).resolve().parents[3]
EXP0009 = REPO / "data" / "runs" / "exp0009"
TAUS = REPO / "data" / "runs" / "exp0008" / "tune" / "dev" / "D100g21d100Vf" / "taus.json"
PLANT_ID, V_ID = "H1000g22p1", "H1000g22p1V"
N_UNITS, SEED = 12, 1


@cache
def tiny_plant() -> PlantSpec22:
    """The sealed plant's id on a 12-unit plan (the real plant has 468 units)."""
    config = HeadlinePresetV22().generator_config(N_UNITS, SEED)
    return PlantSpec22(
        plant_id=PLANT_ID, role=Role.SEALED, scale=1000, seed=SEED, target_sheets=1000,
        n_units=N_UNITS, predicted_sheets=plan_plant(config).sheet_count,
        document_untagged=real_document_flags(N_UNITS, SEED),
    )  # fmt: skip


def tiny_identity() -> IdentitySpec22:
    """The V corpus of `tiny_plant`."""
    return IdentitySpec22(v_id=V_ID, plant_id=PLANT_ID, seed=SEED, n_units=N_UNITS)


def tiny_spec() -> CorpusSpecV22:
    """The corpus spec of the tiny V corpus."""
    return corpus_spec_v22(tiny_identity(), tiny_plant())


@cache
def _built_once() -> Path:
    directory = Path(mkdtemp(prefix="exp0009-p2-")) / "deciders"
    identity_commands.build(tiny_spec(), directory)
    identity_commands.decide_free(directory, TAUS)
    return directory


def fresh_decided(tmp_path: Path) -> Path:
    """A private copy of the built corpus with its d0, d1 and d2 decisions (never overwritten)."""
    target = tmp_path / "deciders"
    shutil.copytree(_built_once(), target)
    return target


def write_sealed_ingest(out_dir: Path) -> Path:
    """The tiny plant loaded as the sealed plant (no variants, no links), files only."""
    from plantgraph.ingest.__main__ import _write_result

    result = run_synthetic(
        corpus_id=PLANT_ID,
        generator_config=tiny_plant().generator_config(),
        split_config=HeadlinePresetV22().split_config(SEED),
        check=False,
        settings=None,
        store_profile="plant_lines",
    )
    _write_result(result, out_dir)
    return out_dir / "ingest.json"


def fresh_built(tmp_path: Path) -> Path:
    """A private copy of the built corpus with only `corpus.json` and `pairs.json`."""
    target = tmp_path / "deciders"
    target.mkdir()
    for name in ("corpus.json", "pairs.json"):
        shutil.copyfile(_built_once() / name, target / name)
    return target
