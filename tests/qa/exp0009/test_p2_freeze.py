"""P2 freeze: readiness rules on stub git facts, and the write-once hash files."""

from __future__ import annotations

from pathlib import Path

import pytest

from plantgraph.qa.exp0008.freeze import FreezeRefused
from plantgraph.qa.exp0009 import launcher_p2_freeze as lf
from plantgraph.qa.exp0009 import p2_freeze, p2_plan

HEAD = "a" * 40
NAMED = "b" * 40
GOOD_TEXT = f"# PREREG_P2\n\n{p2_freeze.SCOPE_SENTENCE}\n\nP2 code commit: `{NAMED}`\n"


def _facts(**changes: object) -> p2_freeze.ReadinessFacts:
    base: dict[str, object] = {
        "prereg_text": GOOD_TEXT, "prereg_porcelain": "", "head": HEAD,
        "changed_since_named": ("docs/private/x.md", "data/runs/exp0009/prereg/plan_p2.json"),
        "end_done": True, "smoke_recorded": HEAD, "changed_since_smoke": (),
        "free_bytes": 10 * 2**30,
    }  # fmt: skip
    return p2_freeze.ReadinessFacts(**{**base, **changes})


def test_a_good_state_is_ready() -> None:
    assert p2_freeze.readiness_problems(_facts()) == []
    p2_freeze.require_ready(_facts())


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"prereg_text": GOOD_TEXT + "<<FILL the plan>>"}, "<<FILL"),
        ({"prereg_text": f"P2 code commit: {NAMED}\n"}, "scope sentence"),
        ({"prereg_porcelain": " M PREREG_P2.md"}, "not committed"),
        ({"prereg_porcelain": "?? PREREG_P2.md"}, "not committed"),
        ({"changed_since_named": ("src/plantgraph/qa/x.py",)}, "src/plantgraph/qa/x.py"),
        ({"prereg_text": GOOD_TEXT.replace("P2 code commit", "Code")}, "P2 code commit"),
        ({"end_done": False}, "END.done"),
        ({"smoke_recorded": None}, "SMOKE_P2_PASSED is missing"),
        ({"smoke_recorded": NAMED, "changed_since_smoke": ("src/a.py",)}, "stale"),
        ({"free_bytes": 2**30}, "GB free"),
    ],
)
def test_readiness_refuses(change: dict[str, object], expected: str) -> None:
    facts = _facts(**change)
    assert any(expected in p for p in p2_freeze.readiness_problems(facts))
    with pytest.raises(FreezeRefused, match="expected P2 to be ready"):
        p2_freeze.require_ready(facts)


def test_a_smoke_at_an_older_commit_is_fine_when_no_frozen_file_changed() -> None:
    assert p2_freeze.readiness_problems(_facts(smoke_recorded=NAMED)) == []


def test_the_scope_sentence_survives_line_wrapping_and_an_en_dash() -> None:
    wrapped = p2_freeze.SCOPE_SENTENCE.replace("E1-E4", "E1\u2013E4").replace(". ", ".\n")
    text = f"P2 code commit: {NAMED}\n{wrapped}\n"
    assert p2_freeze.readiness_problems(_facts(prereg_text=text)) == []


def test_all_problems_are_listed_together() -> None:
    problems = p2_freeze.readiness_problems(_facts(end_done=False, free_bytes=0))
    assert len(problems) == 2


def test_the_frozen_paths_name_p1_and_p2_scripts_and_exclude_the_demo() -> None:
    paths = p2_freeze.P2_FROZEN_PATHS
    assert ":!src/plantgraph/demo" in paths
    for needed in ("lib.sh", "run_p2.sh", "stages_p2", "inputs_p2", "uv.lock"):
        assert any(p.endswith(needed) for p in paths), needed


def test_write_freeze_writes_the_commit_and_hashes_once(tmp_path: Path) -> None:
    prereg, code = tmp_path / "prereg", tmp_path / "a.py"
    prereg.mkdir()
    code.write_text("x = 1\n", encoding="utf-8")
    assert p2_freeze.write_freeze(prereg, "E11", HEAD, [code]) == 1
    assert (prereg / "E11.commit").read_text(encoding="utf-8") == HEAD + "\n"
    assert (prereg / "E11.sha256").read_text(encoding="utf-8").endswith("a.py\n")
    with pytest.raises(FileExistsError):
        p2_freeze.write_freeze(prereg, "E11", HEAD, [code])


def test_write_freeze_with_another_id_is_independent(tmp_path: Path) -> None:
    code = tmp_path / "a.py"
    code.write_text("x = 1\n", encoding="utf-8")
    p2_freeze.write_freeze(tmp_path, "E11", HEAD, [code])
    p2_freeze.write_freeze(tmp_path, "E12", NAMED, [code])  # a later stage's own freeze id
    assert (tmp_path / "E12.commit").read_text(encoding="utf-8") == NAMED + "\n"


def test_a_half_written_freeze_is_refused_before_writing_anything(tmp_path: Path) -> None:
    code = tmp_path / "a.py"
    code.write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "E11.sha256").write_text("old\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        p2_freeze.write_freeze(tmp_path, "E11", HEAD, [code])
    assert not (tmp_path / "E11.commit").exists()


def _root_with_plan(tmp_path: Path) -> Path:
    root = tmp_path / "exp0009"
    (root / "prereg").mkdir(parents=True)
    specs = tuple(
        p2_plan.IdentitySpec22(v_id=f"H1000g22p{k}V", plant_id=f"H1000g22p{k}", seed=k, n_units=9)
        for k in (1, 2)
    )
    plan = p2_plan.P2Plan(
        identity=specs, seeds_sha256="s", plan_sha256="p", taus_sha256="t", headline_n=180
    )
    p2_plan.write_p2_plan(root / "prereg" / p2_plan.PLAN_P2_FILE, plan)
    return root


def test_d11_covers_each_v_corpus_and_its_source_and_is_written_once(tmp_path: Path) -> None:
    root = _root_with_plan(tmp_path)
    files = lf.d11_files(root)
    assert len(files) == 8  # per plant: corpus.json, pairs.json, questions.jsonl, splits.json
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(path.name, encoding="utf-8")

    class Args:
        pass

    args = Args()
    args.root = root  # type: ignore[attr-defined]
    lf.cmd_d11(args)  # type: ignore[arg-type]
    assert len((root / "prereg" / "D11.sha256").read_text(encoding="utf-8").splitlines()) == 8
    with pytest.raises(FileExistsError):
        lf.cmd_d11(args)  # type: ignore[arg-type]


def test_the_p2_hash_files_name_the_inputs_of_the_design(tmp_path: Path) -> None:
    names = {p.name for p in lf.p2_hash_files(tmp_path)}
    assert names == {
        "PREREG_P2.md", "plan_p2.json", "seeds.json", "plan.json", "taus.json",
        "E10.sha256", "D10.sha256",
    }  # fmt: skip
