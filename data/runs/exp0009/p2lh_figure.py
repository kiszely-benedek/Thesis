"""The P2LH figure: accuracy and cost per question against sheet count, full graph against the agent.

Standalone: standard library plus matplotlib, nothing from the project (the project environment has no
matplotlib and `pyproject.toml` / `uv.lock` are frozen), so run it with any Python that has it:

    python data/runs/exp0009/p2lh_figure.py --report-dir data/runs/exp0009/reports/p2lh \
        --v21-dir data/runs/exp0008/reports/ladder

It reads `figure.csv` and `figure_marks.csv` that `p2lh_report` wrote and writes `letra.png` (200 dpi) and
`letra.svg` beside them. Without matplotlib it prints a NOTE and exits 0: the CSVs stand and the figure
can be drawn later. Like `p2l_figure.py` (same colours, Hungarian labels, decimal comma, log x axis,
no title inside the figure), with these changes: lines with markers only (no error-bar whiskers, no
bars), the full graph and the agent are the two bold lines, the accuracy axis is labelled "pontosság".
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

INK, BLUE, GREY, RED = "#1a1a1a", "#1f5fa8", "#666666", "#b03a2e"
SCOPE_COMMON, SCOPE_ALL = "common", "all"
TICKS = (2, 4, 10, 30, 100, 1000)
BOLD, THIN = 2.6, 1.3
#: arm -> (Hungarian label, colour, line width); the two compared arms are bold
ARMS = {
    "ctx-high": ("teljes gráf (ContextRAG)", RED, BOLD),
    "ag": ("ügynök", INK, BOLD),
    "cascade_v4_iso": ("kaszkád", BLUE, THIN),
    "cyp": ("csak lekérdezés", GREY, THIN),
}
MARK_LABELS = {
    "context_wall_W": "kontextusfal (W)",
    "H1000_does_not_fit": "1000 lapos üzem: nem fér be",
}
V21_LABEL = "v2.1 (EXP-0008)"
V21_ARMS = ("ctx-high", "cascade_v4_iso")  # the arms EXP-0008 also measured


@dataclass(frozen=True)
class Point:
    """One arm on one rung: its sheet count, accuracy and cost per question."""

    sheets: int
    acc: float
    cost: float


Series = dict[tuple[str, str], list[Point]]  # (arm, scope) -> points by ascending sheets


def read_series(figure_csv: Path) -> Series:
    """The points of `figure.csv`, grouped by (arm, scope) and sorted by sheet count."""
    series: Series = {}
    with figure_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            point = Point(int(row["n_sheets"]), float(row["acc_at_120"]), float(row["cost_mean"]))
            series.setdefault((row["arm"], row["scope"]), []).append(point)
    return {key: sorted(points, key=lambda p: p.sheets) for key, points in series.items()}


def read_marks(marks_csv: Path) -> dict[str, int]:
    """The vertical marks of `figure_marks.csv`: name -> sheets."""
    with marks_csv.open(newline="", encoding="utf-8") as handle:
        return {row["mark"]: int(row["sheets"]) for row in csv.DictReader(handle)}


def comma(value: float, digits: int) -> str:
    """A number with a decimal comma, as Hungarian text writes it."""
    return f"{value:.{digits}f}".replace(".", ",")


def _setup_pyplot():  # type: ignore[no-untyped-def]
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK,
        "axes.edgecolor": INK, "xtick.color": INK, "ytick.color": INK, "svg.fonttype": "none",
        "axes.spines.top": False, "axes.spines.right": False, "axes.formatter.use_locale": False,
    })  # fmt: skip
    return plt


def _plot_lines(ax, series: Series, scope: str, value) -> None:  # type: ignore[no-untyped-def]
    """One line with round markers per arm; the label feeds the legend."""
    for arm, (label, colour, width) in ARMS.items():
        points = series.get((arm, scope), [])
        if points:
            ax.plot([p.sheets for p in points], [value(p) for p in points], color=colour, lw=width,
                    marker="o", label=label)  # fmt: skip


def _plot_v21(ax, v21: Series | None, scope: str, value) -> None:  # type: ignore[no-untyped-def]
    """The EXP-0008 points as hollow grey circles, for the arms it also measured."""
    if v21 is None:
        return
    for arm in V21_ARMS:
        points = v21.get((arm, scope), [])
        ax.plot([p.sheets for p in points], [value(p) for p in points], ls="", marker="o",
                mfc="none", mec=GREY, color=GREY, label=V21_LABEL)  # fmt: skip


def _plot_accuracy(ax, series: Series, v21: Series | None) -> None:  # type: ignore[no-untyped-def]
    _plot_lines(ax, series, SCOPE_COMMON, lambda p: p.acc)
    _plot_v21(ax, v21, SCOPE_COMMON, lambda p: p.acc)
    ax.set_ylabel("pontosság")
    ax.set_ylim(0, 1.02)


def _plot_cost(ax, series: Series, v21: Series | None) -> None:  # type: ignore[no-untyped-def]
    _plot_lines(ax, series, SCOPE_ALL, lambda p: p.cost)
    _plot_v21(ax, v21, SCOPE_ALL, lambda p: p.cost)
    ax.set_yscale("log")
    ax.set_ylabel("átlagos költség / kérdés (USD)")
    ax.set_xlabel("lapok száma (logaritmikus skála)")


def _mark_lines(axes, marks: dict[str, int]) -> None:  # type: ignore[no-untyped-def]
    for name, sheets in marks.items():
        for ax in axes:
            ax.axvline(sheets, color=GREY, ls="--", lw=1)
        axes[0].text(sheets, 1.0, " " + MARK_LABELS.get(name, name), color=GREY, rotation=90,
                     va="top", ha="right", fontsize=8)  # fmt: skip


def _unique_legend(ax) -> None:  # type: ignore[no-untyped-def]
    """One legend entry per label (the v2.1 overlay adds the same label twice)."""
    handles, labels = ax.get_legend_handles_labels()
    unique = dict(zip(labels, handles, strict=True))
    ax.legend(unique.values(), unique.keys(), frameon=False, loc="lower left", fontsize=8)


def draw(series: Series, marks: dict[str, int], out: Path, v21: Series | None = None) -> list[Path]:
    """Draw the two panels and write `<out>.png` and `<out>.svg`."""
    from matplotlib.ticker import FuncFormatter, NullFormatter

    plt = _setup_pyplot()
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.5, 7.0))
    _plot_accuracy(axes[0], series, v21)
    _plot_cost(axes[1], series, v21)
    _mark_lines(axes, marks)
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: comma(v, 1)))
    axes[1].set_xscale("log")
    axes[1].set_xticks(TICKS)
    axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: str(int(v))))
    axes[1].xaxis.set_minor_formatter(NullFormatter())
    _unique_legend(axes[0])
    paths = [out.with_suffix(".png"), out.with_suffix(".svg")]
    fig.savefig(paths[0], dpi=200, bbox_inches="tight")
    fig.savefig(paths[1], bbox_inches="tight")
    plt.close(fig)
    return paths


def has_matplotlib() -> bool:
    """True when matplotlib can be imported."""
    return importlib.util.find_spec("matplotlib") is not None


def main(argv: list[str] | None = None) -> int:
    """Draw the figure from a report folder; without matplotlib print a NOTE and return 0."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--v21-dir", type=Path, help="EXP-0008's ladder report folder (overlay)")
    args = parser.parse_args(argv)
    if not has_matplotlib():
        print("NOTE: matplotlib is not installed here; the CSVs stand, draw the figure later "
              "with a Python that has it.")  # fmt: skip
        return 0
    series = read_series(args.report_dir / "figure.csv")
    marks = read_marks(args.report_dir / "figure_marks.csv")
    v21 = read_series(args.v21_dir / "figure.csv") if args.v21_dir else None
    for path in draw(series, marks, args.report_dir / "letra", v21):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
