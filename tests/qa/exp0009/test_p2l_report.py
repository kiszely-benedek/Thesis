"""The P2L ladder report: it reproduces EXP-0008's X1-X6, renders partial, and takes the walls."""

from __future__ import annotations

import csv
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from p2_fixtures import REPO

from plantgraph.qa.exp0001.report_models import LadderReport
from plantgraph.qa.exp0009 import p2l_report

EXP0008 = REPO / "data" / "runs" / "exp0008"
LADDER = EXP0008 / "ladder"
V21_IDS = ("H1g21", "H3g21", "H10g21", "H30g21")


def _settings(out_dir: Path) -> p2l_report.LadderSettings:
    """P2L's report code pointed at EXP-0008's ladder (prefix E8, v2.1 ids, no walls)."""
    return p2l_report.LadderSettings(
        ladder_root=LADDER, out_dir=out_dir, ctx_policy_dir=REPO / "data/runs/exp0007/inputs",
        prefix="E8", ladder_ids=V21_IDS, title="EXP-0008 report (v2.1 plants)",
    )  # fmt: skip


def _read(path: Path) -> LadderReport:
    return LadderReport.model_validate_json(path.read_text(encoding="utf-8"))


def test_pointed_at_exp0008_it_reproduces_x1_to_x6(tmp_path: Path) -> None:
    p2l_report.write_p2l_report(_settings(tmp_path))
    mine = _read(tmp_path / "report.json")
    theirs = _read(EXP0008 / "reports" / "ladder" / "report.json")
    assert [(c.id, c.verdict, c.value) for c in mine.claims] == [
        (c.id, c.verdict, c.value) for c in theirs.claims
    ]
    assert mine == theirs  # the whole report, not only the claims


def _cascade_only_runs(tmp_path: Path) -> Path:
    runs = tmp_path / "runs"
    runs.mkdir()
    for source in (LADDER / "runs").glob("E8-[CA][YG]*"):  # E8-CYP-* and E8-AG-*
        if source.is_dir():
            shutil.copytree(source, runs / source.name)
    return runs


def test_a_partial_report_renders_with_contextrag_absent(tmp_path: Path) -> None:
    settings = replace(_settings(tmp_path / "out"), runs_root=_cascade_only_runs(tmp_path))
    report, _ = p2l_report.write_p2l_report(settings)
    policies = {c.policy for c in report.cells}
    assert "ctx-high" not in policies and {"cyp", "ag", "cascade_v4_iso"} <= policies
    verdicts = {c.id: c.verdict for c in report.claims}
    assert [verdicts[x] for x in ("X1", "X2", "X3", "X4", "X5")] == ["NOT_RUN"] * 5
    assert any("ctx-high" in line for line in report.absent)


def _walls_file(path: Path) -> Path:
    """Two wall corpora in `prompt-size` shape, built from EXP-0008's first row."""
    row = json.loads((EXP0008 / "prompt_size.json").read_text(encoding="utf-8"))[0]
    rows = [
        {**row, "corpus_id": "H100g22p1", "sheets": 100, "prompt_chars": 3_900_000},
        {**row, "corpus_id": "H1000g22p1", "sheets": 1013, "prompt_chars": 39_000_000},
    ]
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_the_walls_name_both_plants_and_set_the_mark(tmp_path: Path) -> None:
    settings = replace(_settings(tmp_path / "out"), walls_file=_walls_file(tmp_path / "w.json"))
    report, _ = p2l_report.write_p2l_report(settings)
    x5 = next(c for c in report.claims if c.id == "X5").value
    assert "H100g22p1" in x5 and "H1000g22p1" in x5
    assert "does not fit" in x5.split("H1000g22p1")[1]  # 39 M chars is far above the window
    with (tmp_path / "out" / "figure_marks.csv").open(encoding="utf-8") as handle:
        marks = {row["mark"]: int(row["sheets"]) for row in csv.DictReader(handle)}
    assert marks["H1000_does_not_fit"] == 1013


def test_a_walls_file_without_an_h1000_corpus_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "w.json"
    row = json.loads((EXP0008 / "prompt_size.json").read_text(encoding="utf-8"))[0]
    path.write_text(json.dumps([row]), encoding="utf-8")
    with pytest.raises(ValueError, match="H1000"):
        p2l_report.read_walls(path)
