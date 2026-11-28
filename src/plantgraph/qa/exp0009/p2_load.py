"""Loading a V corpus into Neo4j with one arm's identity links (stage P2E, design §3.1).

An **arm** is one resolver (d0, d2 or d4) whose accepted links decide which differently written
tags are merged into one plant item when the corpus is loaded. The load goes through
`run_synthetic` with the same config, split and variants that built the decider corpus, plus the
arm's links file. As in every EXP-0009 load the database is recreated first (one corpus at a
time), and `settings=None` writes the same files without touching a database (the tests).

The Cypher tier reads a copy of the first load's `ingest.json` kept under `live/corpora/<V>/`: a
reload rewrites the file's timings, but a run freezes that file's hash and refuses to resume on
a changed one, so the copy is made once and never replaced.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Literal

from plantgraph.benchmark.tag_variants import VariantConfig
from plantgraph.ingest.__main__ import _write_result  # the frozen writer, not a copy
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.load_step import NO_MEASUREMENT, StoreMeasurement
from plantgraph.ingest.pipeline import run_synthetic
from plantgraph.qa.exp0009.build import INGEST_FILE
from plantgraph.qa.exp0009.identity_corpus import CorpusSpecV22
from plantgraph.store.neo4j_settings import Neo4jSettings

PROFILE: Literal["plant_lines"] = "plant_lines"


def _read(path: Path) -> dict[str, Any]:
    record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return record


def load_v(
    arm_root: Path,
    spec: CorpusSpecV22,
    links: Path,
    sealed_ingest: Path,
    settings: Neo4jSettings | None,
) -> Path:
    """Load the V corpus of `spec` with the identity links in `links`; return its `ingest.json`.

    Writes `load_tmp/<V>/ingest.json` (replaced on every load) and, once,
    `live/corpora/<V>/ingest.json`.

    Raises:
        ValueError: the loaded corpus is not the sealed plant with the links applied.
    """
    load_dir = arm_root / "load_tmp" / spec.corpus_id
    result = run_synthetic(
        corpus_id=spec.corpus_id,
        generator_config=spec.generator,
        split_config=HeadlinePresetV22().split_config(spec.seed),
        check=False,
        settings=settings,
        store_profile=PROFILE,
        measurement=StoreMeasurement(fresh_database=True) if settings else NO_MEASUREMENT,
        variants=VariantConfig(profile="exp0004", families=spec.families, rate=1.0, seed=spec.seed),
        identity_links_path=links,
    )
    shutil.rmtree(load_dir, ignore_errors=True)
    _write_result(result, load_dir)
    require_loaded_matches_v(load_dir / INGEST_FILE, sealed_ingest, links)
    return keep_first_copy(arm_root, spec.corpus_id, load_dir / INGEST_FILE)


def keep_first_copy(arm_root: Path, v_id: str, loaded: Path) -> Path:
    """Copy `loaded` to `live/corpora/<V>/ingest.json` unless the copy exists; return the copy."""
    target = arm_root / "live" / "corpora" / v_id / INGEST_FILE
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(loaded, target)
    return target


def require_loaded_matches_v(loaded: Path, sealed_ingest: Path, links: Path) -> None:
    """The loaded V corpus has the sealed plant's sheet count and records this links file.

    Raises:
        ValueError: the sheet counts differ, or the recorded links hash is not the file's.
    """
    record, sealed = _read(loaded), _read(sealed_ingest)
    built, found = sealed["counts"]["n_sheets"], record["counts"]["n_sheets"]
    if built != found:
        raise ValueError(
            f"expected the loaded {record['corpus_id']} to have {built} sheets, found {found}"
        )
    recorded = record["config"]["identity"]["sha256"]
    actual = hashlib.sha256(links.read_bytes()).hexdigest()
    if recorded != actual:
        raise ValueError(
            f"expected the loaded corpus to record links sha256 {actual}, found {recorded}"
        )
