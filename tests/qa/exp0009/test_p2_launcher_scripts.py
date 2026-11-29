"""The shell side of T18c: what can be checked without running P1's smoke.

The full smoke (`run_p2.sh --smoke`, over an hour because it runs P1's smoke first) is run by hand
and reported; the one test that runs it is skipped unless `E10_P2_SMOKE_TEST=1` is set.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from plantgraph.qa.exp0009 import p2_freeze

REPO = Path(__file__).resolve().parents[3]
EXP = REPO / "data" / "runs" / "exp0009"
TAUS_SOURCE = REPO / "data" / "runs" / "exp0008" / "tune" / "dev" / "D100g21d100Vf" / "taus.json"
needs_sh = pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")
P2_SCRIPTS = ("run_p2.sh", "launch_p2.sh", "lib_p2.sh", "lib_p2_runs.sh")


def _text(*parts: str) -> str:
    return EXP.joinpath(*parts).read_text(encoding="utf-8")


def _sh(script: str, tmp: Path, **env: str) -> subprocess.CompletedProcess[str]:
    """Run a snippet in a POSIX sh at the repo root."""
    python = sys.executable.replace("\\", "/")
    base = {**os.environ, "E10_ROOT": tmp.as_posix(), "E10_PYTHON": python}
    return subprocess.run(  # noqa: S603
        ["sh", "-c", script], cwd=REPO, env={**base, **env}, capture_output=True, text=True,
        check=False,
    )  # fmt: skip


def _run_p2(tmp: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return _sh("sh data/runs/exp0009/run_p2.sh " + " ".join(args), tmp)


# ---- files and inputs ---------------------------------------------------------------------------


def test_the_tau_copy_is_a_byte_copy_of_exp0008s() -> None:
    copy = EXP / "inputs_p2" / "taus.json"
    assert (
        hashlib.sha256(copy.read_bytes()).digest()
        == hashlib.sha256(TAUS_SOURCE.read_bytes()).digest()
    )


def test_the_template_carries_the_scope_sentence_and_an_unfilled_commit_line() -> None:
    text = _text("prereg", "PREREG_P2.template.md")
    assert " ".join(p2_freeze.SCOPE_SENTENCE.split()) in " ".join(text.split())
    assert (
        p2_freeze.named_head(text) is None
    )  # the line is there but unfilled, so it is not a commit
    assert "P2 code commit: <<FILL" in text


def test_every_p2_script_is_listed_among_the_frozen_paths() -> None:
    listed = "\n".join(p2_freeze.P2_FROZEN_PATHS)
    for name in (*P2_SCRIPTS, "stages_p2", "inputs_p2"):
        assert f"data/runs/exp0009/{name}" in listed


def test_the_readme_gives_the_four_commands_the_design_asks_for() -> None:
    text = _text("README_P2.md")
    assert "Invoke-CimMethod" in text and "launch_p2.sh" in text  # the detached start
    assert "launch_p2.sh --from P2E" in text  # resume
    assert "launcher_p2 raise-ceiling" in text  # the ceiling raise
    assert "sh data/runs/exp0009/demo_load.sh" in text  # the demo database by hand


# ---- the launch wrapper --------------------------------------------------------------------------


@needs_sh
def test_launch_p2_refuses_a_database_other_than_neo4j(tmp_path: Path) -> None:
    result = _sh("sh data/runs/exp0009/launch_p2.sh", tmp_path, NEO4J_DATABASE="ds-someone-else",
                 E10_NEO4J_HOME=tmp_path.as_posix())  # fmt: skip
    assert result.returncode == 2
    assert "ds-someone-else" in result.stderr and "NEO4J_DATABASE" in result.stderr


def test_launch_p2_pins_the_database_then_appends_to_the_p2_log() -> None:
    text = _text("launch_p2.sh")
    assert text.index("export NEO4J_DATABASE=neo4j") < text.index("exec sh ")
    assert ">> data/runs/exp0009/run_p2.log" in text and "run_p2.sh" in text


@needs_sh
def test_run_p2_refuses_force_outside_a_smoke_and_an_unknown_force(tmp_path: Path) -> None:
    outside = _run_p2(tmp_path, "--force", "i0")
    assert outside.returncode == 2 and "--smoke only" in outside.stderr
    unknown = _run_p2(tmp_path, "--smoke", "--force", "nonsense")
    assert unknown.returncode == 2 and "nonsense" in unknown.stderr


@needs_sh
def test_run_p2_refuses_an_unknown_stage(tmp_path: Path) -> None:
    result = _run_p2(tmp_path, "--smoke", "--from", "P1c")
    assert result.returncode == 2 and "unknown stage" in result.stderr


# ---- the libraries -------------------------------------------------------------------------------


_LIBS = (
    ". data/runs/exp0009/lib.sh; . data/runs/exp0009/lib_plants.sh; . data/runs/exp0009/lib_p2.sh"
)


@needs_sh
def test_a_stop_names_run_p2_and_the_launch_wrapper_never_run_all(tmp_path: Path) -> None:
    out = _sh(
        f"{_LIBS}; resume_command P2E; SMOKE=yes; resume_command P2B", tmp_path
    ).stdout.splitlines()
    assert out[0] == "sh data/runs/exp0009/launch_p2.sh --from P2E"
    assert (
        out[1]
        == f"E10_ROOT={tmp_path.as_posix()} sh data/runs/exp0009/run_p2.sh --from P2B --smoke"
    )


@needs_sh
def test_the_shell_frozen_paths_are_the_python_ones(tmp_path: Path) -> None:
    out = _sh(f'{_LIBS}; echo "$P2_FROZEN_PATHS"', tmp_path).stdout.strip()
    assert out.split() == list(p2_freeze.P2_FROZEN_PATHS)


def _frozen_root(tmp: Path) -> Path:
    """A root whose E11 and P2 hash files verify, so only the git facts are in question."""
    prereg = tmp / "prereg"
    prereg.mkdir(parents=True)
    probe = tmp / "probe.txt"
    probe.write_text("frozen\n", encoding="utf-8")
    line = f"{hashlib.sha256(probe.read_bytes()).hexdigest()} *{probe.as_posix()}\n"
    for name in ("E11.sha256", "P2.sha256"):
        (prereg / name).write_bytes(
            line.encode("utf-8")
        )  # bytes: sha256sum rejects a CRLF line end
    (prereg / "E11.commit").write_text("1" * 40 + "\n", encoding="utf-8")
    return tmp


@needs_sh
@pytest.mark.parametrize("force", ["dirty-tree", "wrong-head"])
def test_a_smoke_stub_of_the_git_facts_stops_require_frozen_p2_for_the_user(
    tmp_path: Path, force: str
) -> None:
    root = _frozen_root(tmp_path)
    script = f'{_LIBS}; SMOKE=yes; FORCE={force}; mkdir -p "$LOGS" "$STATE"; require_frozen_p2'
    result = _sh(script, root)
    assert result.returncode == 10
    assert "[needs the user]" in result.stdout
    assert "launch_p2" not in result.stdout and "run_p2.sh --from" in (
        (root / "state" / "STOPPED").read_text(encoding="utf-8")
    )


@needs_sh
def test_require_frozen_p2_passes_when_hashes_and_git_facts_are_clean(tmp_path: Path) -> None:
    root = _frozen_root(tmp_path)
    result = _sh(
        f'{_LIBS}; SMOKE=yes; mkdir -p "$LOGS" "$STATE"; require_frozen_p2; echo clean', root
    )
    assert result.returncode == 0 and "clean" in result.stdout


@needs_sh
def test_a_changed_frozen_file_stops_require_frozen_p2(tmp_path: Path) -> None:
    root = _frozen_root(tmp_path)
    (root / "probe.txt").write_text("changed\n", encoding="utf-8")
    result = _sh(f'{_LIBS}; SMOKE=yes; mkdir -p "$LOGS" "$STATE"; require_frozen_p2', root)
    assert result.returncode == 10 and "E11 freeze" in result.stdout


@needs_sh
def test_p2_needs_database_follows_the_run_and_its_replay(tmp_path: Path) -> None:
    script = f""". data/runs/exp0009/lib.sh; . data/runs/exp0009/lib_p2_runs.sh
SD="{tmp_path.as_posix()}/arm"; mkdir -p "$SD/runs" "$SD/replays"
p2_needs_database R1 yes && echo "no run: load"
: > "$SD/runs/R1.complete"
p2_needs_database R1 yes && echo "no replay: load"
: > "$SD/replays/INF-R1.replayed"
p2_needs_database R1 yes || echo "all done: skip"
"""
    assert _sh(script, tmp_path).stdout.splitlines() == [
        "no run: load",
        "no replay: load",
        "all done: skip",
    ]


def test_the_stages_load_through_the_pending_check_and_gate_the_rehome_proof() -> None:
    text = _text("stages_p2", "p2e.sh")
    assert "p2_needs_database" in text and "other_fields_equal" in text
    assert "source_graph_hash_equal" in text and "manifest_equal_modulo_reference_tags" in text


def test_p2end_restores_the_demo_database_after_the_reports_and_before_it_stops() -> None:
    text = _text("stages_p2", "p2end.sh")
    restore, stop = text.index("demo_database   # LAST"), text.index("these reports failed")
    assert text.index("p2end_try summary") < restore < stop


def test_no_p1_launcher_file_is_edited_by_p2() -> None:
    names = [
        "run_all.sh",
        "launch.sh",
        "lib.sh",
        "lib_plants.sh",
        "lib_runs.sh",
        "demo_load.sh",
        "README.md",
    ]
    changed = subprocess.run(  # noqa: S603
        ["git", "diff", "--name-only", "HEAD", "--", "data/runs/exp0009/stages",
         *[f"data/runs/exp0009/{n}" for n in names]],
        cwd=REPO, capture_output=True, text=True, check=True,
    )  # fmt: skip
    assert changed.stdout.strip() == ""


# ---- the smoke itself (manual) ----


@needs_sh
@pytest.mark.skipif(
    os.environ.get("E10_P2_SMOKE_TEST") != "1", reason="the smoke takes over an hour"
)
def test_the_smoke_passes_with_zero_paid_calls(tmp_path: Path) -> None:
    result = _run_p2(tmp_path, "--smoke")
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    assert (tmp_path / "SMOKE_P2_PASSED").read_text(encoding="utf-8").strip() == p2_freeze_head()


def p2_freeze_head() -> str:
    """HEAD, as the smoke records it."""
    done = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
    )  # noqa: S603, S607
    return done.stdout.strip()
