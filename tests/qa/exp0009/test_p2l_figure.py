"""The P2L figure script: the readers run in the project environment, drawing needs matplotlib."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest
from p2_fixtures import EXP0009, REPO

SCRIPT = EXP0009 / "p2l_figure.py"
LADDER_REPORT = REPO / "data" / "runs" / "exp0008" / "reports" / "ladder"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("p2l_figure", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass looks its module up here
    spec.loader.exec_module(module)
    return module


figure = _load_script()


def test_read_series_returns_the_arms_and_points_of_exp0008() -> None:
    series = figure.read_series(LADDER_REPORT / "figure.csv")
    arms = {arm for arm, _scope in series}
    assert arms == {"ctx-high", "cyp", "ag", "cascade_v4_iso"}
    common = series[("cascade_v4_iso", "common")]
    assert [p.sheets for p in common] == [1, 3, 11, 32]  # ascending
    assert [p.sheets for p in series[("ctx-high", "all")]] == [1, 3, 11]  # none at 32 sheets
    first = series[("ctx-high", "common")][0]
    assert (first.corpus_id, first.n) == ("H1g21", 68)
    assert first.ci_low < first.acc < first.ci_high


def test_read_marks_returns_both_marks() -> None:
    marks = figure.read_marks(LADDER_REPORT / "figure_marks.csv")
    assert marks == {"H1000_does_not_fit": 1001, "context_wall_W": 67}


def test_the_decimal_comma() -> None:
    assert figure.comma(0.8, 1) == "0,8"


def test_without_matplotlib_the_script_notes_and_succeeds(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    monkeypatch.setattr(figure, "has_matplotlib", lambda: False)
    assert figure.main(["--report-dir", str(tmp_path)]) == 0  # no figure.csv needed: it stops first
    assert "NOTE" in capsys.readouterr().out


def test_the_figure_is_drawn_when_matplotlib_imports(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    series = figure.read_series(LADDER_REPORT / "figure.csv")
    marks = figure.read_marks(LADDER_REPORT / "figure_marks.csv")
    paths = figure.draw(series, marks, tmp_path / "figure", v21=series)
    assert [p.suffix for p in paths] == [".png", ".svg"]
    assert all(p.stat().st_size > 1000 for p in paths)
