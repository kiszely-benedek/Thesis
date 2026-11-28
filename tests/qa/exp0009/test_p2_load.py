"""P2 V load: the arm's links reach the loaded corpus, and the sealed questions rehome onto it."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from p2_fixtures import EXP0009, V_ID, fresh_decided, tiny_spec, write_sealed_ingest

from plantgraph.exp0004 import rehome
from plantgraph.exp0004.commands import write_links
from plantgraph.qa.exp0009 import identity_source, p2_load


@pytest.fixture(scope="module")
def sealed_ingest(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return write_sealed_ingest(tmp_path_factory.mktemp("sealed"))


def _load(tmp_path: Path, sealed: Path, arm: str) -> tuple[Path, Path]:
    """Load the tiny V corpus with `arm`'s links (files only); return (ingest.json, links)."""
    decided = fresh_decided(tmp_path / arm)
    links = write_links(decided, arm)
    return p2_load.load_v(tmp_path / arm / "arm", tiny_spec(), links, sealed, None), links


def _record(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_p2_load_merges_exactly_the_links_of_the_arm(tmp_path: Path, sealed_ingest: Path) -> None:
    d0, _ = _load(tmp_path, sealed_ingest, "d0")
    d2, links = _load(tmp_path, sealed_ingest, "d2")
    n_links = len(json.loads(links.read_text(encoding="utf-8"))["links"])
    assert n_links == 1
    # `resolution.n_identity_groups` counts the merged identity groups; here one link, one group
    assert _record(d0)["resolution"]["n_identity_groups"] == 0
    assert _record(d2)["resolution"]["n_identity_groups"] == n_links
    items_d0 = _record(d0)["layer_counts"]["n_plant_items"]
    items_d2 = _record(d2)["layer_counts"]["n_plant_items"]
    assert items_d0 - items_d2 == n_links  # each merged link removes one plant item


def test_p2_load_keeps_the_first_ingest_copy_only(tmp_path: Path, sealed_ingest: Path) -> None:
    kept, links = _load(tmp_path, sealed_ingest, "d2")
    assert kept == tmp_path / "d2" / "arm" / "live" / "corpora" / V_ID / "ingest.json"
    kept.write_text("sentinel", encoding="utf-8")
    p2_load.load_v(tmp_path / "d2" / "arm", tiny_spec(), links, sealed_ingest, None)
    assert kept.read_text(encoding="utf-8") == "sentinel"  # a reload never replaces the copy
    reloaded = tmp_path / "d2" / "arm" / "load_tmp" / V_ID / "ingest.json"
    assert _record(reloaded)["corpus_id"] == V_ID


def test_p2_load_refuses_a_links_file_that_changed_after_the_load(
    tmp_path: Path, sealed_ingest: Path
) -> None:
    kept, links = _load(tmp_path, sealed_ingest, "d2")
    loaded = tmp_path / "d2" / "arm" / "load_tmp" / V_ID / "ingest.json"
    links.write_text(links.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ValueError, match="links sha256"):
        p2_load.require_loaded_matches_v(loaded, sealed_ingest, links)


def test_p2_load_refuses_another_sheet_count(tmp_path: Path, sealed_ingest: Path) -> None:
    kept, links = _load(tmp_path, sealed_ingest, "d2")
    other = tmp_path / "other.json"
    record = _record(sealed_ingest)
    record["counts"]["n_sheets"] += 1
    other.write_text(json.dumps(record), encoding="utf-8")
    loaded = tmp_path / "d2" / "arm" / "load_tmp" / V_ID / "ingest.json"
    with pytest.raises(ValueError, match="sheets"):
        p2_load.require_loaded_matches_v(loaded, other, links)


def test_p2_load_result_rehomes_the_scope_r_questions(tmp_path: Path, sealed_ingest: Path) -> None:
    kept, _ = _load(tmp_path, sealed_ingest, "d2")
    questions = EXP0009 / "questions" / "H1000g22p1" / "questions.jsonl"
    source = tmp_path / "source.jsonl"
    source.write_bytes(b"".join(identity_source.scope_r_lines(questions)))
    proof = tmp_path / "proof.json"
    rehome.main(
        [
            "--source", str(source),
            "--variant-corpus-id", V_ID,
            "--sealed-corpus-id", "H1000g22p1",
            "--out", str(tmp_path / "rehomed.jsonl"),
            "--proof", str(proof),
            "--sealed-ingest", str(sealed_ingest),
            "--variant-ingest", str(kept),
        ]
    )  # fmt: skip
    written = rehome.RehomeProof.model_validate_json(proof.read_text(encoding="utf-8"))
    assert written.n_questions == 235
    assert written.other_fields_equal
    assert written.source_graph_hash_equal
    assert written.manifest_equal_modulo_reference_tags
    assert written.n_variant_references_variant > 0 == written.n_variant_references_sealed
