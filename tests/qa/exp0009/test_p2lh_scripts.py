"""The shell side of stage P2LH: static checks that need no smoke run (`run_p2lh.sh --smoke`)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from plantgraph.qa.exp0009 import p2l_freeze

REPO = Path(__file__).resolve().parents[3]
EXP = REPO / "data" / "runs" / "exp0009"
SRC = REPO / "src" / "plantgraph" / "qa" / "exp0009"
P2LH_SCRIPTS = ("run_p2lh.sh", "launch_p2lh.sh", "lib_p2lh.sh", "stages_p2lh.sh")
needs_sh = pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")


def _text(name: str) -> str:
    return (EXP / name).read_text(encoding="utf-8")


@needs_sh
@pytest.mark.parametrize("name", P2LH_SCRIPTS)
def test_every_script_is_valid_shell(name: str) -> None:
    result = subprocess.run(["sh", "-n", str(EXP / name)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_the_git_check_leaves_out_exactly_the_new_python_files() -> None:
    listed = set(re.findall(r":!(src/\S+\.py)", _text("lib_p2lh.sh")))
    on_disk = {f"src/plantgraph/qa/exp0009/{path.name}" for path in SRC.glob("*p2lh*.py")}
    assert listed == on_disk and len(listed) == 5


def test_stops_and_resume_name_run_p2lh_and_never_a_older_launcher() -> None:
    lib = _text("lib_p2lh.sh")
    resume = lib.split("resume_command() {", 1)[1].split("\n}", 1)[0]
    assert "run_p2lh.sh --from" in resume and "run_p2l.sh" not in resume
    for name in P2LH_SCRIPTS:
        assert "run_all.sh --from" not in _text(name), name


def test_the_state_and_outputs_stay_out_of_p2_and_p2l_folders() -> None:
    assert "STATE=$ROOT/state_p2lh" in _text("lib_p2lh.sh")
    for name in P2LH_SCRIPTS:
        # the only mention of P2L's own `state/` is the read of its closing marker
        mentions = re.findall(r"\$ROOT/state/\w+\.\w+", _text(name))
        assert set(mentions) <= {"$ROOT/state/P2LEND.done"}, (name, mentions)
    stages = _text("stages_p2lh.sh")
    assert "reports/p2l/" not in stages and "$ROOT/p2l/" not in stages


def test_the_cap_and_the_cost_key_come_from_the_p2lh_launcher() -> None:
    lib = _text("lib_p2lh.sh")
    assert "$L4 run-cap" in lib and "$L4 cost-key" in lib
    assert "$L3 run-cap" not in lib and "$L3 cost-key" not in lib


def test_the_paid_run_is_the_registered_arm_and_deadline() -> None:
    lib = _text("lib_p2lh.sh")
    assert "p2l_arm_spec CTX" in lib and "--concurrency 4" in lib
    assert "--allow-prefix no" in lib
    assert "P2L_CTX_DEADLINE_S=300" in (EXP / "lib_p2l_runs.sh").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["E10", "E11", "P2", "E12", "P2L", "D12"])
def test_the_older_hash_files_still_verify(name: str) -> None:
    path = EXP / "prereg" / f"{name}.sha256"
    assert p2l_freeze.hash_file_verifies(path, REPO), name
