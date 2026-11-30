"""P2L freeze: readiness rules on stub facts, hash verification and the write-once files."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from p2_fixtures import EXP0009, REPO
from test_p2l_money import _ladder_root

from plantgraph.qa.exp0008.freeze import FreezeRefused
from plantgraph.qa.exp0009 import launcher_p2l, p2l_freeze

HEAD = "a" * 40
NAMED = "b" * 40
GOOD_TEXT = f"# PREREG_P2L\n\n{p2l_freeze.P2L_SCOPE_SENTENCE}\n\nP2L code commit: `{NAMED}`\n"


def _facts(**changes: object) -> p2l_freeze.ReadinessFacts:
    base: dict[str, object] = {
        "prereg_text": GOOD_TEXT, "prereg_porcelain": "", "head": HEAD,
        "changed_since_named": ("docs/private/x.md", "data/runs/exp0009/prereg/plan_p2l.json"),
        "p2_closed": True, "smoke_recorded": HEAD, "changed_since_smoke": (),
        "free_bytes": 10 * 2**30, "runs_left_usd": 4.0313, "failed_hash_files": (),
    }  # fmt: skip
    return p2l_freeze.ReadinessFacts(**{**base, **changes})


def test_a_good_state_is_ready() -> None:
    assert p2l_freeze.readiness_problems(_facts()) == []
    p2l_freeze.require_ready(_facts())


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"prereg_text": GOOD_TEXT + "<<FILL the plan>>"}, "<<FILL"),
        ({"prereg_text": f"P2L code commit: {NAMED}\n"}, "scope sentence"),
        ({"prereg_porcelain": " M PREREG_P2L.md"}, "not committed"),
        ({"prereg_porcelain": "?? plan_p2l.json"}, "not committed"),
        ({"changed_since_named": ("src/plantgraph/qa/x.py",)}, "src/plantgraph/qa/x.py"),
        ({"prereg_text": GOOD_TEXT.replace("P2L code commit", "Code")}, "P2L code commit"),
        ({"p2_closed": False}, "P2END.done"),
        ({"smoke_recorded": None}, "SMOKE_P2L_PASSED is missing"),
        ({"smoke_recorded": NAMED, "changed_since_smoke": ("src/a.py",)}, "stale"),
        ({"free_bytes": 2**30}, "GB free"),
        ({"runs_left_usd": 4.0299}, "at least $4.03"),
        ({"failed_hash_files": ("E10.sha256",)}, "E10.sha256"),
        ({"failed_hash_files": ("E11.sha256",)}, "E11.sha256"),
        ({"failed_hash_files": ("P2.sha256",)}, "P2.sha256"),
    ],
)
def test_readiness_refuses(change: dict[str, object], expected: str) -> None:
    facts = _facts(**change)
    assert any(expected in p for p in p2l_freeze.readiness_problems(facts))
    with pytest.raises(FreezeRefused, match="expected P2L to be ready"):
        p2l_freeze.require_ready(facts)


def test_a_smoke_at_an_older_commit_is_fine_when_no_frozen_file_changed() -> None:
    assert p2l_freeze.readiness_problems(_facts(smoke_recorded=NAMED)) == []


def test_all_problems_are_listed_together() -> None:
    assert len(p2l_freeze.readiness_problems(_facts(p2_closed=False, free_bytes=0))) == 2


def test_the_scope_sentence_survives_line_wrapping_and_an_en_dash() -> None:
    wrapped = p2l_freeze.P2L_SCOPE_SENTENCE.replace("E1-E4", "E1–E4").replace(". ", ".\n")
    text = f"P2L code commit: {NAMED}\n{wrapped}\n"
    assert p2l_freeze.readiness_problems(_facts(prereg_text=text)) == []


def test_the_template_carries_the_scope_sentence() -> None:
    template = (EXP0009 / "prereg" / "PREREG_P2L.template.md").read_text(encoding="utf-8")
    assert " ".join(p2l_freeze.P2L_SCOPE_SENTENCE.split()) in " ".join(template.split())


def test_the_frozen_paths_extend_p2s_with_the_p2l_scripts() -> None:
    paths = p2l_freeze.P2L_FROZEN_PATHS
    assert ":!src/plantgraph/demo" in paths and "uv.lock" in paths
    for needed in ("run_p2.sh", "run_p2l.sh", "lib_p2l_runs.sh", "stages_p2l", "inputs_p2l"):
        assert any(p.endswith(needed) for p in paths), needed
    assert any(p.endswith("p2l_figure.py") for p in paths)


# ---- verifying the older freezes ---------------------------------------------------------------


def _hashed(tmp_path: Path, name: str, text: str) -> str:
    """Write a file and return its `<sha256> *<name>` line."""
    data = text.encode()
    (tmp_path / name).write_bytes(data)  # bytes: no newline translation on Windows
    return f"{hashlib.sha256(data).hexdigest()} *{name}"


def test_a_hash_file_verifies_until_a_file_changes_or_goes_missing(tmp_path: Path) -> None:
    lines = [_hashed(tmp_path, "a.txt", "one\n"), _hashed(tmp_path, "b.txt", "two\n")]
    hashes = tmp_path / "E.sha256"
    hashes.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert p2l_freeze.hash_file_verifies(hashes, tmp_path)
    (tmp_path / "b.txt").write_text("changed\n", encoding="utf-8")
    assert not p2l_freeze.hash_file_verifies(hashes, tmp_path)
    (tmp_path / "b.txt").unlink()
    assert not p2l_freeze.hash_file_verifies(hashes, tmp_path)


def test_failed_hash_files_names_the_failing_and_the_missing(tmp_path: Path) -> None:
    prereg = tmp_path / "prereg"
    prereg.mkdir()
    (prereg / "E10.sha256").write_text(_hashed(tmp_path, "a.txt", "x\n") + "\n", encoding="utf-8")
    (prereg / "E11.sha256").write_text("0" * 64 + " *a.txt\n", encoding="utf-8")
    assert p2l_freeze.failed_hash_files(prereg, tmp_path) == ("E11.sha256", "P2.sha256")


def test_the_real_older_freezes_verify() -> None:
    """P2L must never break E10, E11 or P2 (design section 12, rules for every task)."""
    assert p2l_freeze.failed_hash_files(EXP0009 / "prereg", REPO) == ()


# ---- the write-once files ----------------------------------------------------------------------


def _root_with_prereg_files(tmp_path: Path) -> tuple[Path, list[Path], list[Path]]:
    """A tmp root holding every file `P2L.sha256` covers, and two stand-in frozen files."""
    root = tmp_path / "exp"
    (root / "prereg").mkdir(parents=True)
    hashed = p2l_freeze.p2l_hash_files(root)
    for path in hashed:
        path.write_text(f"{path.name}\n", encoding="utf-8")
    frozen = [tmp_path / "a.py", tmp_path / "b.py"]
    for path in frozen:
        path.write_text(f"{path.name} = 1\n", encoding="utf-8")
    return root, frozen, hashed


def test_the_p2l_hash_covers_the_registered_files(tmp_path: Path) -> None:
    root = tmp_path / "exp"
    names = [p.name for p in p2l_freeze.p2l_hash_files(root)]
    assert names == [
        "PREREG_P2L.md", "plan_p2l.json", "seeds.json", "plan.json", "PREREG.sha256",
        "E10.sha256", "E11.sha256", "D11.sha256", "P2.sha256", "D10.sha256",
    ]  # fmt: skip


def test_the_freeze_writes_three_files_once(tmp_path: Path) -> None:
    root, frozen, hashed = _root_with_prereg_files(tmp_path)
    assert p2l_freeze.write_p2l_freeze(root, HEAD, frozen, hashed) == (2, len(hashed))
    prereg = root / "prereg"
    assert (prereg / "E12.commit").read_text(encoding="utf-8") == HEAD + "\n"
    assert len((prereg / "E12.sha256").read_text(encoding="utf-8").splitlines()) == 2
    assert (prereg / "P2L.sha256").is_file()
    with pytest.raises(FileExistsError, match="E12.commit"):
        p2l_freeze.write_p2l_freeze(root, HEAD, frozen, hashed)


def test_the_freeze_writes_nothing_when_one_of_the_three_exists(tmp_path: Path) -> None:
    root, frozen, hashed = _root_with_prereg_files(tmp_path)
    (root / "prereg" / "P2L.sha256").write_text("kept\n", encoding="utf-8")
    with pytest.raises(FileExistsError, match="P2L.sha256"):
        p2l_freeze.write_p2l_freeze(root, HEAD, frozen, hashed)
    assert not (root / "prereg" / "E12.commit").exists()


def test_the_freeze_refuses_a_missing_file_before_writing(tmp_path: Path) -> None:
    root, frozen, hashed = _root_with_prereg_files(tmp_path)
    hashed[0].unlink()
    with pytest.raises(FileNotFoundError, match="PREREG_P2L.md"):
        p2l_freeze.write_p2l_freeze(root, HEAD, frozen, hashed)
    assert not (root / "prereg" / "E12.commit").exists()


def test_d12_lists_the_built_inputs_of_every_rung(tmp_path: Path) -> None:
    files = p2l_freeze.d12_files(tmp_path, ["H1g22", "H3g22"])
    names = [str(f.relative_to(tmp_path)).replace("\\", "/") for f in files]
    assert names == [
        "p2l/ladder/corpora/H1g22/ingest.json", "p2l/ladder/corpora/H1g22/rules.json",
        "p2l/ladder/corpora/H1g22/gates.json", "p2l/ladder/questions/H1g22/questions.jsonl",
        "p2l/ladder/corpora/H3g22/ingest.json", "p2l/ladder/corpora/H3g22/rules.json",
        "p2l/ladder/corpora/H3g22/gates.json", "p2l/ladder/questions/H3g22/questions.jsonl",
        "p2l/ladder/prompt_size.json", "p2l/walls/prompt_size.json", "p2l/estimate.json",
    ]  # fmt: skip


def test_the_d12_command_writes_once_and_names_a_missing_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _ladder_root(tmp_path)
    assert launcher_p2l.main(["d12", "--root", str(root)]) == 1  # nothing is built yet
    assert "ingest.json" in capsys.readouterr().err
    for path in p2l_freeze.d12_files(root, ["H1g22", "H3g22", "H10g22", "H30g22"]):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("built", encoding="utf-8")
    assert launcher_p2l.main(["d12", "--root", str(root)]) == 0
    assert "D12.sha256: 19 files" in capsys.readouterr().out
    assert launcher_p2l.main(["d12", "--root", str(root)]) == 1  # written once
