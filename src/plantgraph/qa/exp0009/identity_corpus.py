"""The v2.2 twin of `exp0004.corpus.Corpus`: one variant corpus built from a v2.2 plant.

EXP-0004's `Corpus` builds its plant with the v2.1 preset and a size search, and EXP-0004 is
frozen, so this module builds the same thing from an explicit `GeneratorConfigV22`: generate,
split, re-write the reference tags (`apply_tag_variants`), localize, and block (find the candidate
pairs a decider will judge). Everything after the build is EXP-0004's own code, which reads only
the attributes `CorpusV22` sets.
"""

from __future__ import annotations

import time

from pydantic import BaseModel, model_validator

from plantgraph.benchmark.splitter import split
from plantgraph.benchmark.tag_variants import VariantConfig, apply_tag_variants
from plantgraph.benchmark.v2.config_v22 import GeneratorConfigV22
from plantgraph.exp0004.corpus import (
    Corpus,
    CorpusSpec,
    _candidates,
    draw_index,
    gold_group_index,
)
from plantgraph.exp0004.description import CorpusDescription
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.pipeline import generate_plant_graph
from plantgraph.qa.exp0009.p2_plan import IdentitySpec22
from plantgraph.qa.exp0009.plan import PlantSpec22
from plantgraph.resolution.localize import localize


class CorpusSpecV22(CorpusSpec):
    """`CorpusSpec` plus the v2.2 generator config that makes the plant."""

    generator: GeneratorConfigV22

    @model_validator(mode="after")
    def _preset_duplication_rate(self) -> CorpusSpecV22:
        preset = HeadlinePresetV22().duplication_rate
        if self.duplication_rate != preset:
            raise ValueError(
                f"expected the preset duplication rate {preset} (the split uses it), "
                f"got {self.duplication_rate}"
            )
        return self


class CorpusFileV22(BaseModel):
    """What `build` writes as `corpus.json`: the v2.2 spec to rebuild from, and what came out."""

    spec: CorpusSpecV22
    description: CorpusDescription


def corpus_spec_v22(identity: IdentitySpec22, plant: PlantSpec22) -> CorpusSpecV22:
    """The spec of one V corpus: the sealed plant's generator, plus the variant families.

    Raises:
        ValueError: the identity spec and the plan's plant disagree on id, seed or size.
    """
    if (identity.plant_id, identity.seed, identity.n_units) != (
        plant.plant_id,
        plant.seed,
        plant.n_units,
    ):
        raise ValueError(
            f"expected {identity.v_id} to be built from {plant.plant_id} "
            f"(seed {plant.seed}, {plant.n_units} units), found {identity}"
        )
    return CorpusSpecV22(
        corpus_id=identity.v_id,
        target_sheets=plant.target_sheets,
        seed=plant.seed,
        duplication_rate=identity.duplication_rate,
        families=identity.families,
        generator=plant.generator_config(),
    )


class CorpusV22(Corpus):
    """One localized v2.2 variant corpus with its candidates, gold groups and variant draws."""

    spec: CorpusSpecV22

    def __init__(self, spec: CorpusSpecV22) -> None:  # noqa: D107
        started = time.perf_counter()
        self.spec = spec
        plant = generate_plant_graph(spec.generator)
        self.generate_s = time.perf_counter() - started
        sheets, manifest = split(plant, HeadlinePresetV22().split_config(spec.seed))
        # the same variant configuration as `ingest --tag-variants` and exp0004's `Corpus`
        config = VariantConfig(profile="exp0004", families=spec.families, rate=1.0, seed=spec.seed)
        varied, self.manifest, self.draws = apply_tag_variants(sheets, manifest, config)
        self.sheets, self.occurrence_map = localize(varied)
        self.n_units = spec.generator.n_units
        self.candidates = _candidates(self.sheets)
        self.gold_group_of = gold_group_index(self.manifest, self.occurrence_map, self.sheets)
        self.draw_of = draw_index(self.draws, self.occurrence_map, self.sheets)
