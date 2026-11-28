"""The identity report: paths of the plain and V arms, the plumbing, and (opt-in) the real files.

The two `slow` tests load 1,000-sheet graphs (about 7 minutes per arm view); run them with
`P2_SLOW=1 uv run pytest tests/qa/exp0009/test_p2_report.py -k slow`.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest
from p2_fixtures import EXP0009, REPO

from plantgraph.exp0004 import e2e_report_load
from plantgraph.exp0004.e2e_report_load import ArmInput, headline_ids
from plantgraph.exp0004.e2e_report_models import ArmData, E2EReport
from plantgraph.qa.cascade.policy import load_policy
from plantgraph.qa.exp0009 import identity_report as ir
from plantgraph.qa.exp0009 import identity_source

EXP0008 = REPO / "data" / "runs" / "exp0008"
R5_1000 = EXP0008 / "reports" / "r5_1000"
PLANT = "H1000g22p1"
slow = pytest.mark.skipif(not os.environ.get("P2_SLOW"), reason="set P2_SLOW=1 (hours of loading)")


def test_s9_reads_p1cs_paths() -> None:
    arm = ir.p1c_plain(EXP0009).arm_input(PLANT)
    assert arm.cypher_run == EXP0009 / "p1c" / "runs" / f"S9-CYP-{PLANT}"
    assert arm.agent_run == EXP0009 / "p1c" / "runs" / f"S9-AG-{PLANT}"
    assert arm.questions_root == EXP0009 / "questions"
    assert arm.corpora_root == EXP0009 / "corpora"
    assert arm.label == "R5"
    assert arm.cypher_run.is_dir() and arm.agent_run.is_dir()


def test_the_s7_prefix_gives_what_the_frozen_script_reads() -> None:
    arm = ir.exp0008_plain(R5_1000).arm_input("H1000g21p1")
    assert arm.cypher_run == R5_1000 / "runs" / "S7-CYP-H1000g21p1"
    assert arm.questions_root == R5_1000 / "questions"
    assert arm.corpora_root == R5_1000 / "corpora"


def test_v_input_has_the_e2e_layout() -> None:
    arm = ir.v_input(Path("e2e"), "H1000g22p1V", "d2")
    assert arm.label == "V-d2"
    assert arm.cypher_run == Path("e2e/d2/live/runs/E2E-CYP-H1000g22p1V-d2")
    assert arm.questions_root == Path("e2e/d2/questions")
    assert arm.corpora_root == Path("e2e/d2/live/corpora")


def test_the_r_only_source_gives_180_headline_ids_through_the_frozen_loader(tmp_path: Path) -> None:
    root = tmp_path / "data" / "runs" / "exp0009"
    shutil.copytree(EXP0009 / "questions" / PLANT, root / "questions" / PLANT)
    identity_source.identity_source(root, PLANT, EXP0009 / "D10.sha256")
    source_root = root / "p2" / "identity" / "source"
    questions, ids = headline_ids(source_root, PLANT, 180)
    assert len(questions) == 235
    assert len(ids) == 180


def _fake_arm(label: str, ids: set[str]) -> ArmData:
    correct = {q: label != "V-d0" for q in sorted(ids)}  # V-d0 answers nothing right
    return ArmData(label=label, correct=correct, outcomes={}, spend_usd=0.0)


def test_the_report_loads_five_arms_per_plant_and_titles_itself(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[ArmInput] = []

    def fake_load(arm: ArmInput, policy: object, cutoff: float, ids: object, n: int) -> ArmData:
        seen.append(arm)
        return _fake_arm(arm.label, set(ids))  # type: ignore[call-overload]

    monkeypatch.setattr(ir, "load_arm", fake_load)
    plain = ir.exp0008_plain(R5_1000, "S7")
    report = ir.build_identity_report(
        plain, tmp_path / "e2e", R5_1000 / "questions", [("H1000g21p1", "H1000g21p1V")], 220
    )
    assert [a.label for a in seen] == ["R5", "V-d0", "V-d2", "V-d4"]
    assert seen[0].cypher_run.name == "S7-CYP-H1000g21p1"
    assert seen[1].cypher_run.name == "E2E-CYP-H1000g21p1V-d0"
    assert report.n_questions == 220
    ir.write_identity_report(report, tmp_path / "out")
    text = (tmp_path / "out" / "report.md").read_text(encoding="utf-8")
    assert text.startswith("# EXP-0009 P2 end-to-end identity report (v2.2 plants)")
    assert "plain arm" in text and "## Pre-registered claims" in text
    E2EReport.model_validate_json((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))


@slow
def test_slow_on_exp0008_files_it_reproduces_the_claim_rows() -> None:
    old = json.loads((EXP0008 / "reports" / "e2e" / "report.json").read_text(encoding="utf-8"))
    plants = [(f"H1000g21p{k}", f"H1000g21p{k}V") for k in range(1, 6)]
    report = ir.build_identity_report(
        ir.exp0008_plain(R5_1000, "S7"), EXP0008 / "m8b" / "e2e", R5_1000 / "questions", plants, 220
    )
    assert json.loads(report.model_dump_json())["claims"] == old["claims"]


@slow
def test_slow_the_p1c_plain_arm_loads_with_the_180_headline_questions(tmp_path: Path) -> None:
    root = tmp_path / "data" / "runs" / "exp0009"
    shutil.copytree(EXP0009 / "questions" / PLANT, root / "questions" / PLANT)
    identity_source.identity_source(root, PLANT, EXP0009 / "D10.sha256")
    _, ids = headline_ids(root / "p2" / "identity" / "source", PLANT, 180)
    plain = ir.p1c_plain(EXP0009).arm_input(PLANT)
    arm = e2e_report_load.load_arm(plain, load_policy(ir.POLICY_PATH), 120.0, ids, 180)
    assert len(arm.correct) == 180
