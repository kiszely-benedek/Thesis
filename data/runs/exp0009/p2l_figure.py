"""The P2L ladder figure: accuracy and cost against sheet count, cascade against ContextRAG.

Standalone: standard library plus matplotlib, nothing from the project. The project environment has
no matplotlib (and `pyproject.toml` / `uv.lock` are frozen), so run it with any Python that has it:

    python data/runs/exp0009/p2l_figure.py --report-dir reports/p2l/ladder \
        --v21-dir ../exp0008/reports/ladder

It reads `figure.csv` and `figure_marks.csv` that `p2l_report` wrote and writes `figure.png`
(200 dpi) and `figure.svg` beside them. Without matplotlib it prints a NOTE and exits 0: the CSVs
stand and the figure can be drawn later. Style follows `docs/.../abrak/ch8/abrak8.py`
(Hungarian labels, decimal comma, no title inside the figure).
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

INK, BLUE, GREY, RED, LIGHT = "#1a1a1a", "#1f5fa8", "#666666", "#b03a2e", "#e8f0f8"
SCOPE_COMMON, SCOPE_ALL = "common", "all"
TICKS = (2, 4, 10, 30, 100, 1000)
#: arm -> (Hungarian label, colour, line width); the two compared arms are bold
ARMS = {
    "ctx-high": ("ContextRAG (magas)", RED, 2.4),
    "cascade_v4_iso": ("kaszkád", BLUE, 2.4),
    "ag": ("csak ügynök", INK, 1.0),
    "cyp": ("csak lekérdezés", GREY, 1.0),
}
MARK_LABELS = {
    "context_wall_W": "kontextusfal (W)",
    "H1000_does_not_fit": "1000 lapos üzem: nem fér be",
}
V21_LABEL = "v2.1 (EXP-0008)"


@dataclass(frozen=True)
class Point:
    """One arm on one rung: its sheet count, accuracy with its interval, and cost per question."""

    corpus_id: str
    sheets: int
    n: int
    acc: float
    ci_low: float
    ci_high: float
    cost: float


Series = dict[tuple[str, str], list[Point]]  # (arm, scope) -> points by ascending sheets


def read_series(figure_csv: Path) -> Series:
    """The points of `figure.csv`, grouped by (arm, scope) and sorted by sheet count."""
    series: Series = {}
    with figure_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            point = Point(
                corpus_id=row["corpus_id"], sheets=int(row["n_sheets"]), n=int(row["n"]),
                acc=float(row["acc_at_120"]), ci_low=float(row["acc_ci_low"]),
                ci_high=float(row["acc_ci_high"]), cost=float(row["cost_mean"]),
            )  # fmt: skip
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


def _plot_accuracy(ax, series: Series, v21: Series | None) -> None:  # type: ignore[no-untyped-def]
    for arm, (label, colour, width) in ARMS.items():
        points = series.get((arm, SCOPE_COMMON), [])
        if not points:
            continue
        x = [p.sheets for p in points]
        err = [[p.acc - p.ci_low for p in points], [p.ci_high - p.acc for p in points]]
        ax.errorbar(x, [p.acc for p in points], yerr=err, color=colour, lw=width, marker="o",
                    capsize=3, label=label)  # fmt: skip
    ax.set_ylabel("pontosság (acc@120)")
    ax.set_ylim(0, 1.02)
    _plot_v21(ax, v21, SCOPE_COMMON, lambda p: p.acc)


def _plot_cost(ax, series: Series, v21: Series | None) -> None:  # type: ignore[no-untyped-def]
    for arm, (_label, colour, width) in ARMS.items():
        points = series.get((arm, SCOPE_ALL), [])
        if points:
            ax.plot([p.sheets for p in points], [p.cost for p in points], color=colour, lw=width,
                    marker="o")  # fmt: skip
    ax.set_yscale("log")
    ax.set_ylabel("átlagos költség / kérdés (USD)")
    ax.set_xlabel("lapok száma (logaritmikus skála)")
    _plot_v21(ax, v21, SCOPE_ALL, lambda p: p.cost)


def _plot_v21(ax, v21: Series | None, scope: str, value) -> None:  # type: ignore[no-untyped-def]
    """The EXP-0008 points as hollow grey markers, for the two compared arms only."""
    if v21 is None:
        return
    for arm in ("ctx-high", "cascade_v4_iso"):
        points = v21.get((arm, scope), [])
        ax.plot([p.sheets for p in points], [value(p) for p in points], ls="", marker="o",
                mfc="none", mec=GREY, color=GREY, label=V21_LABEL)  # fmt: skip


def _mark_lines(axes, marks: dict[str, int]) -> None:  # type: ignore[no-untyped-def]
    top = axes[0]
    for name, sheets in marks.items():
        for ax in axes:
            ax.axvline(sheets, color=GREY, ls="--", lw=1)
        top.text(sheets, 1.0, " " + MARK_LABELS.get(name, name), color=GREY, rotation=90,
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
    for path in draw(series, marks, args.report_dir / "figure", v21):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
