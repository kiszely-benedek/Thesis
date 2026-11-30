"""The smoke's stand-ins and the small commands T19d added (wall plants, cost key, prompt gate)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from p2_fixtures import REPO

from plantgraph.qa.exp0001.prompt_size import PromptSize, size_from_counts
from plantgraph.qa.exp0009 import launcher_p2l, p2l_freeze, p2l_money, p2l_plan, p2l_smoke
from plantgraph.qa.exp0009.p2l_report import P2L_LADDER_IDS

REAL = REPO / "data" / "runs" / "exp0009"
IDS = P2L_LADDER_IDS


@pytest.fixture(scope="module")
def smoke_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A smoke folder as `run_p2l.sh --smoke` prepares it, with its plan written."""
    root = tmp_path_factory.mktemp("p2l-smoke")
    p2l_smoke.prepare(root, REAL)
    p2l_smoke.write_smoke_plan(root)
    return root


# ---- the stand-ins ------------------------------------------------------------------------------


def test_prepare_copies_files_that_verify_against_the_repository(smoke_root: Path) -> None:
    prereg = smoke_root / "prereg"
    for name in ("E10.sha256", "E11.sha256", "P2.sha256"):
        assert p2l_freeze.hash_file_verifies(prereg / name, REPO), name
    assert (smoke_root / "state" / "P2END.done").is_file()
    assert (smoke_root / "D10.sha256").is_file()
    assert (smoke_root / "inputs_p2l" / "always_ctx_high.json").is_file()


def test_the_stand_in_prereg_holds_the_scope_sentence(smoke_root: Path) -> None:
    text = (smoke_root / "prereg" / p2l_freeze.PREREG_FILE).read_text(encoding="utf-8")
    assert p2l_freeze.P2L_SCOPE_SENTENCE in text


def test_the_smoke_plan_has_the_real_rung_ids_on_tiny_dev_plants(smoke_root: Path) -> None:
    plan = p2l_plan.read_p2l_plan(smoke_root / "prereg" / p2l_plan.PLAN_P2L_FILE)
    assert tuple(r.corpus_id for r in plan.rungs) == IDS
    assert [r.contextrag for r in plan.rungs] == [True, True, True, False]
    sheets = [r.predicted_sheets for r in plan.rungs]
    assert sheets == sorted(sheets) and max(sheets) <= 4
    assert all(r.seed < 1000 for r in plan.rungs)  # dev seeds: no drawn-seed check applies
    assert all(all(r.document_untagged) for r in plan.rungs)


def test_the_smoke_plan_keeps_the_real_wall_plants(smoke_root: Path) -> None:
    plan = p2l_plan.read_p2l_plan(smoke_root / "prereg" / p2l_plan.PLAN_P2L_FILE)
    assert plan.wall_plants == ("H100g22p1", "H1000g22p1")


def test_the_smoke_plan_is_written_once(smoke_root: Path) -> None:
    with pytest.raises(FileExistsError):
        p2l_smoke.write_smoke_plan(smoke_root)


def test_the_wall_stand_ins_are_built_under_the_wall_plants_ids(smoke_root: Path) -> None:
    written = p2l_smoke.build_wall_stand_ins(smoke_root)
    assert [p.parent.name for p in written] == ["H100g22p1", "H1000g22p1"]
    for path in written:
        assert json.loads(path.read_text(encoding="utf-8"))["corpus_id"] == path.parent.name


# ---- the window gate ----------------------------------------------------------------------------


def _hand_plan() -> p2l_plan.P2LPlan:
    rungs = tuple(
        p2l_plan.LadderRung22(
            corpus_id=rung_id, nominal_sheets=nominal, seed=1, rule="fewest_units_reaching",
            n_units=1, predicted_sheets=2, predicted_process_sheets=1,
            document_untagged=(True,), contextrag=nominal <= 10,
        )
        for rung_id, nominal in zip(IDS, (1, 3, 10, 30), strict=True)
    )  # fmt: skip
    return p2l_plan.P2LPlan(
        rungs=rungs, h1_candidates_tried=(1,), wall_plants=("H100g22p1", "H1000g22p1"),
        seeds_sha256="0" * 64, plan_sha256="0" * 64,
    )  # fmt: skip


def _size(corpus_id: str, context_chars: int) -> PromptSize:
    return size_from_counts(corpus_id, sheets=2, nodes=10, context_chars=context_chars)


def test_the_window_gate_passes_small_prompts_and_ignores_the_30_sheet_rung() -> None:
    sizes = [_size(i, 50_000) for i in IDS[:3]] + [_size("H30g22", 5_000_000)]
    assert p2l_money.window_problems(sizes, _hand_plan()) == []


def test_the_window_gate_names_a_prompt_past_the_price_step() -> None:
    sizes = [_size("H1g22", 50_000), _size("H3g22", 800_000), _size("H10g22", 50_000)]
    problems = p2l_money.window_problems(sizes, _hand_plan())
    assert len(problems) == 1 and problems[0].startswith("H3g22") and "price step" in problems[0]


def test_the_window_gate_names_a_prompt_that_does_not_fit_and_a_missing_one() -> None:
    sizes = [_size("H1g22", 50_000), _size("H3g22", 3_000_000)]
    problems = p2l_money.window_problems(sizes, _hand_plan())
    assert any(p.startswith("H3g22") and "window" in p for p in problems)
    assert "H10g22: no prompt size measured" in problems


# ---- the commands -------------------------------------------------------------------------------


@pytest.fixture
def planned_root(tmp_path: Path) -> Path:
    (tmp_path / "prereg").mkdir()
    p2l_plan.write_p2l_plan(tmp_path / "prereg" / p2l_plan.PLAN_P2L_FILE, _hand_plan())
    return tmp_path


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = launcher_p2l.main(list(argv))
    return code, capsys.readouterr().out


def test_wall_plants_prints_the_two_ids(
    planned_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = _run(capsys, "wall-plants", "--root", str(planned_root))
    assert code == 0 and out.split() == ["H100g22p1", "H1000g22p1"]


def test_cost_key_prints_the_designs_figure(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run(capsys, "cost-key", "--rung", "H3g22", "--arm", "ctx")
    assert code == 0 and float(out) == 0.008574


def test_cost_key_refuses_contextrag_on_the_30_sheet_rung(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert launcher_p2l.main(["cost-key", "--rung", "H30g22", "--arm", "ctx"]) == 1
    assert "ctx-H30g22" in capsys.readouterr().err


def _write_sizes(root: Path, sizes: list[PromptSize]) -> None:
    folder = root / "p2l" / "ladder"
    folder.mkdir(parents=True, exist_ok=True)
    rows = [size.model_dump(mode="json") for size in sizes]
    (folder / "prompt_size.json").write_text(json.dumps(rows), encoding="utf-8")


def test_prompt_gate_passes_small_prompts(
    planned_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_sizes(planned_root, [_size(i, 50_000) for i in IDS])
    code, out = _run(capsys, "prompt-gate", "--root", str(planned_root))
    assert code == 0 and "fits" in out


def test_prompt_gate_stops_on_a_prompt_past_the_price_step(
    planned_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_sizes(planned_root, [_size("H1g22", 50_000), _size("H3g22", 800_000)])
    assert launcher_p2l.main(["prompt-gate", "--root", str(planned_root)]) == 1
    assert "H3g22" in capsys.readouterr().err
