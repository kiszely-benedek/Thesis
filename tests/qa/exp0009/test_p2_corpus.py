"""P2 decider corpus: the v2.2 twin builds, rebuilds, decides once and never overwrites."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from p2_fixtures import TAUS, fresh_built, fresh_decided, tiny_plant, tiny_spec

from plantgraph.exp0004 import storage
from plantgraph.exp0004.pairs import PairFile
from plantgraph.qa.exp0009 import identity_commands
from plantgraph.qa.exp0009.identity_corpus import (
    CorpusFileV22,
    CorpusSpecV22,
    CorpusV22,
    corpus_spec_v22,
)
from plantgraph.qa.exp0009.p2_plan import IdentitySpec22


def test_p2_corpus_builds_with_candidates_and_the_i0_field(tmp_path: Path) -> None:
    directory = tmp_path / "v"
    corpus_file = identity_commands.build(tiny_spec(), directory)
    blocking = corpus_file.description.blocking
    assert blocking.n_candidates > 0
    assert blocking.pair_completeness == 1.0  # gate I0 reads this field
    assert corpus_file.description.n_sheets == tiny_plant().predicted_sheets
    with pytest.raises(FileExistsError):
        identity_commands.build(tiny_spec(), directory)


def test_p2_corpus_rebuild_agrees_with_build(tmp_path: Path) -> None:
    directory = fresh_built(tmp_path)
    corpus = identity_commands.rebuild(directory)  # raises if the pairs differ
    stored = storage.read_model(storage.pairs_path(directory), PairFile).pairs
    assert [p.index for p in stored] == list(range(len(corpus.candidates.pairs)))
    assert isinstance(corpus, CorpusV22)


def test_p2_corpus_rebuild_refuses_a_changed_pairs_file(tmp_path: Path) -> None:
    directory = fresh_built(tmp_path)
    pairs = storage.pairs_path(directory)
    document = json.loads(pairs.read_text(encoding="utf-8"))
    document["pairs"][0]["is_true"] = not document["pairs"][0]["is_true"]
    pairs.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="rebuilt corpus"):
        identity_commands.rebuild(directory)


def test_p2_corpus_file_round_trips_the_generator(tmp_path: Path) -> None:
    directory = fresh_built(tmp_path)
    text = storage.corpus_path(directory).read_text(encoding="utf-8")
    corpus_file = CorpusFileV22.model_validate_json(text)
    assert corpus_file.spec.generator == tiny_plant().generator_config()
    assert CorpusFileV22.model_validate_json(corpus_file.model_dump_json()) == corpus_file


def test_p2_decide_free_runs_d0_d1_d2_on_one_rebuild(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = fresh_built(tmp_path)
    rebuilds: list[CorpusSpecV22] = []
    real = identity_commands.CorpusV22

    def counting_corpus(spec: CorpusSpecV22) -> CorpusV22:
        rebuilds.append(spec)
        return real(spec)

    monkeypatch.setattr(identity_commands, "CorpusV22", counting_corpus)
    runs = identity_commands.decide_free(directory, TAUS)
    assert len(rebuilds) == 1
    assert list(runs) == ["d0", "d1", "d2"]
    for decider_id in runs:
        assert storage.decision_path(directory, decider_id).is_file()
    assert len(runs["d0"].link_set.links) == 0 and len(runs["d2"].link_set.links) == 1


def test_p2_decide_free_refuses_to_overwrite_before_rebuilding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = fresh_decided(tmp_path)
    monkeypatch.setattr(identity_commands, "CorpusV22", lambda spec: pytest.fail("rebuilt"))
    with pytest.raises(FileExistsError, match="decision file"):
        identity_commands.decide_free(directory, TAUS)


def test_p2_corpus_spec_refuses_a_mismatched_plant() -> None:
    wrong = IdentitySpec22(v_id="H1000g22p1V", plant_id="H1000g22p1", seed=2, n_units=12)
    with pytest.raises(ValueError, match="H1000g22p1V"):
        corpus_spec_v22(wrong, tiny_plant())


def test_p2_corpus_spec_needs_the_preset_duplication_rate() -> None:
    fields = tiny_spec().model_dump() | {"duplication_rate": 1.0}
    with pytest.raises(ValueError, match="duplication rate"):
        CorpusSpecV22.model_validate(fields)
