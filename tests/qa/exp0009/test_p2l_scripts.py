"""The shell side of stage P2L: static checks, and (opt in) the whole smoke chain."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from plantgraph.qa.exp0009 import p2l_freeze

REPO = Path(__file__).resolve().parents[3]
EXP = REPO / "data" / "runs" / "exp0009"
needs_sh = pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")
needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
#: P1's and P2's launcher files, which T19d must not have touched (design section 12, T19d test 4)
OLDER_LAUNCHER_FILES = (
    "run_all.sh", "lib.sh", "lib_plants.sh", "lib_runs.sh", "launch.sh", "demo_load.sh",
    "readiness.sh", "stages", "README.md", "run_p2.sh", "launch_p2.sh", "lib_p2.sh",
    "lib_p2_runs.sh", "stages_p2", "README_P2.md", "inputs", "inputs_p2",
)  # fmt: skip
P2L_SCRIPTS = (
    "run_p2l.sh", "launch_p2l.sh", "lib_p2l.sh", "lib_p2l_runs.sh",
    *(f"stages_p2l/{name}.sh" for name in ("p2lf", "p2lb", "p2lc", "p2lx", "p2lend")),
)  # fmt: skip


def _text(*parts: str) -> str:
    return EXP.joinpath(*parts).read_text(encoding="utf-8")


def _env(tmp: Path, **extra: str) -> dict[str, str]:
    python = sys.executable.replace("\\", "/")
    return {**os.environ, "E10_ROOT": tmp.as_posix(), "E10_PYTHON": python, **extra}


def _sh(args: list[str], tmp: Path, **env: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["sh", *args], cwd=REPO, env=_env(tmp, **env), capture_output=True, text=True, check=False
    )


# ---- the files are well formed -----------------------------------------------------------------


@needs_sh
@pytest.mark.parametrize("name", P2L_SCRIPTS)
def test_every_p2l_script_parses(name: str) -> None:
    command = ["sh", "-n", str(EXP / name)]
    done = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
    assert done.returncode == 0, done.stderr


def test_p2l_inputs_are_byte_copies_of_exp0007s() -> None:
    for name in ("always_ctx_high.json", "always_ctx_low.json"):
        copy = (EXP / "inputs_p2l" / name).read_bytes()
        assert copy == (REPO / "data" / "runs" / "exp0007" / "inputs" / name).read_bytes()


def test_the_p2l_scripts_are_all_listed_in_the_frozen_paths() -> None:
    frozen = " ".join(p2l_freeze.P2L_FROZEN_PATHS)
    for name in P2L_SCRIPTS:
        top = name.split("/")[0]
        assert f"data/runs/exp0009/{top}" in frozen, name


def test_the_template_holds_the_scope_sentence() -> None:
    template = _text("prereg", "PREREG_P2L.template.md")
    norm = " ".join(template.replace("–", "-").split())
    assert " ".join(p2l_freeze.P2L_SCOPE_SENTENCE.split()) in norm


def test_lib_p2l_runs_copies_the_four_functions_and_does_not_source_the_frozen_one() -> None:
    text = _text("lib_p2l_runs.sh")
    for name in ("p2l_arm_spec", "p2l_paid_run", "p2l_replay_run", "p2l_run_checks"):
        assert f"{name}()" in text
    assert "lib_p2_runs.sh" not in "\n".join(
        line for line in _text("run_p2l.sh").splitlines() if line.startswith(". ")
    )


def test_contextrag_gets_300_seconds_and_a_ctx_health_check() -> None:
    text = _text("lib_p2l_runs.sh")
    assert "P2L_CTX_DEADLINE_S=300" in text and "AR_HEALTH=ctx" in text


# ---- launch_p2l.sh -----------------------------------------------------------------------------


@needs_sh
def test_launch_refuses_a_database_other_than_neo4j_at_the_start(tmp_path: Path) -> None:
    result = _sh(
        ["data/runs/exp0009/launch_p2l.sh"], tmp_path,
        NEO4J_DATABASE="ds-someone-else", E10_NEO4J_HOME=tmp_path.as_posix(),
    )  # fmt: skip
    assert result.returncode == 2
    assert "ds-someone-else" in result.stderr and "NEO4J_DATABASE" in result.stderr


def test_launch_pins_the_database_before_it_executes_and_appends_to_its_own_log() -> None:
    text = _text("launch_p2l.sh")
    assert text.index("export NEO4J_DATABASE=neo4j") < text.index("exec sh ")
    assert 'exec sh data/runs/exp0009/run_p2l.sh "$@" >> data/runs/exp0009/run_p2l.log 2>&1' in text


@needs_sh
def test_run_p2l_refuses_force_without_smoke_and_unknown_choices(tmp_path: Path) -> None:
    assert _sh(["data/runs/exp0009/run_p2l.sh", "--force", "g0k"], tmp_path).returncode == 2
    bad_force = _sh(["data/runs/exp0009/run_p2l.sh", "--smoke", "--force", "i0"], tmp_path)
    assert bad_force.returncode == 2 and "g0k|questions|common" in bad_force.stderr
    bad_stage = _sh(["data/runs/exp0009/run_p2l.sh", "--smoke", "--from", "P2E"], tmp_path)
    assert bad_stage.returncode == 2 and "P2LF P2LB P2LC P2LX P2LEND" in bad_stage.stderr


# ---- the older freezes and files stay as they were ---------------------------------------------


@needs_sh
@pytest.mark.parametrize("name", ["E10", "E11", "P2"])
def test_the_older_freezes_still_verify(name: str) -> None:
    done = subprocess.run(  # noqa: S603, S607
        ["sha256sum", "-c", "--quiet", f"data/runs/exp0009/prereg/{name}.sha256"],
        cwd=REPO, capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stdout + done.stderr


@needs_git
def test_no_p1_or_p2_launcher_file_differs_from_head() -> None:
    paths = [f"data/runs/exp0009/{name}" for name in OLDER_LAUNCHER_FILES]
    for command in (["diff", "--name-only", "HEAD"], ["status", "--porcelain"]):
        done = subprocess.run(  # noqa: S603, S607
            ["git", *command, "--", *paths], cwd=REPO, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0 and done.stdout.strip() == "", done.stdout


# ---- a finished freeze is never rewritten ------------------------------------------------------


@needs_sh
def test_p2lf_refuses_to_run_again_once_e12_is_written_and_p2lf_is_done(tmp_path: Path) -> None:
    script = """. data/runs/exp0009/lib.sh; . data/runs/exp0009/lib_plants.sh
. data/runs/exp0009/lib_p2l.sh; . data/runs/exp0009/lib_p2l_runs.sh
. data/runs/exp0009/stages_p2l/p2lf.sh
ensure_dirs; CUR_STAGE=P2LF; exec 4>&1; LAUNCHER_FD4=yes
printf 'frozen\\n' > "$PREREG/E12.sha256"; : > "$STATE/P2LF.done"
stage_P2LF
"""
    result = _sh(["-c", script], tmp_path)
    assert result.returncode == 10, result.stdout + result.stderr
    assert "P2LF refuses to run again" in result.stdout
    assert (tmp_path / "prereg" / "E12.sha256").read_text(encoding="utf-8") == "frozen\n"
    assert "[needs the user]" in (tmp_path / "state" / "STOPPED").read_text(encoding="utf-8")


@needs_sh
def test_a_stop_while_a_ladder_plant_is_loaded_names_the_demo_restore(tmp_path: Path) -> None:
    script = """. data/runs/exp0009/lib.sh; . data/runs/exp0009/lib_plants.sh
. data/runs/exp0009/lib_p2l.sh; ensure_dirs; CUR_STAGE=P2LC; exec 4>&1; LAUNCHER_FD4=yes
: > "$STATE/p2l_db_ladder"
stop_run infra "boom"
"""
    result = _sh(["-c", script], tmp_path)
    assert result.returncode == 10
    assert "sh data/runs/exp0009/demo_load.sh" in result.stdout
    stopped = (tmp_path / "state" / "STOPPED").read_text(encoding="utf-8")
    assert "launch_p2l.sh --from P2LC" in stopped


# ---- the whole smoke chain (opt in: it takes minutes) ------------------------------------------

#: (--force, --from, the stop class it must end in, what the stop must say); None = from the start
CHAIN = (
    ("dirty-tree", None, "[needs the user]", "uncommitted or untracked change since E12"),
    ("wrong-head", "P2LB", "[needs the user]", "changed in a commit since E12"),
    ("g0k", "P2LB", "[needs the user]", "G0k-ladder failed"),
    ("questions", "P2LB", "[needs the user]", "questions failed"),
    ("common", "P2LB", "[needs the user]", "common failed"),
    ("window", "P2LB", "[needs the user]", "window failed"),
    ("estimate", "P2LB", "[needs the user]", "estimate failed"),
    ("cap", "P2LB", "[top-up or restart]", "reached its spend cap"),
    ("ctx-guard", "P2LC", "[needs the user]", "projected ContextRAG spend"),
)
run_chain = pytest.mark.skipif(
    os.environ.get("P2L_SMOKE_CHAIN") != "1", reason="set P2L_SMOKE_CHAIN=1 to run the smoke chain"
)


def _smoke(tmp: Path, *options: str) -> tuple[subprocess.CompletedProcess[str], str]:
    done = _sh(["data/runs/exp0009/run_p2l.sh", "--smoke", *options], tmp)
    stopped = tmp / "state" / "STOPPED"
    return done, stopped.read_text(encoding="utf-8") if stopped.is_file() else ""


@run_chain
@needs_sh
def test_the_smoke_chain_stops_where_forced_resumes_and_ends_passed(tmp_path: Path) -> None:
    for force, start, stop_class, said in CHAIN:
        options = ["--force", force, *(["--from", start] if start else [])]
        done, stopped = _smoke(tmp_path, *options)
        assert done.returncode == 10, f"{force}: {done.stdout[-1500:]}{done.stderr[-500:]}"
        assert stop_class in stopped and said in stopped, f"{force}: {stopped}"
        assert "run_p2l.sh --from" in stopped and "--smoke" in stopped
    done, _ = _smoke(tmp_path, "--from", "P2LX")
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-500:]
    assert (tmp_path / "SMOKE_P2L_PASSED").read_text(encoding="utf-8").strip() == _head()
    assert _providers_of_calls(tmp_path) == {"smoke"}  # every answer came from the fake transport
    assert "skip step build_H1g22 (done)" in _smoke(tmp_path, "--from", "P2LB")[0].stdout
    again, stopped = _smoke(tmp_path, "--from", "P2LF")
    assert again.returncode == 10 and "refuses to run again" in stopped


def _providers_of_calls(root: Path) -> set[str]:
    """The provider of every call the smoke recorded (a real call would name a real one)."""
    rows = [
        json.loads(line)
        for path in (root / "p2l" / "ladder" / "runs").glob("*/calls.jsonl")
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    return {row["response"]["provider"] for row in rows}


def _head() -> str:
    command = ["git", "rev-parse", "HEAD"]
    done = subprocess.run(command, cwd=REPO, capture_output=True, text=True, check=True)  # noqa: S603
    return done.stdout.strip()
