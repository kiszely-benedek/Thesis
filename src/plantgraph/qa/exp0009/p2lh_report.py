"""The P2LH report: the full graph (ContextRAG high) against the agent and the cascade, four rungs.

Scoring, scopes, paired bootstrap and the slope are the frozen EXP-0001 functions. New here: the
pair (full graph, agent), the 30-sheet ContextRAG run that lives in `p2lh/runs/`, a deadline table
and a self-check that the three P2L rungs still give the registered X1 slope. Exploratory: added
after the P2L results were known (ADR-0073). `write_p2lh_report` is the only writer.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from plantgraph.qa.cascade.evaluate import DEFAULT_CUTOFF_S
from plantgraph.qa.cascade.models import CascadePolicy
from plantgraph.qa.exp0001.ladder_stats import SizeSample, log10_sheets, slope_interval
from plantgraph.qa.exp0001.report_cells import (
    N_BOOT,
    SEED,
    Scope,
    accuracy_differences,
    build_delta,
    cells_of_corpus,
    make_scopes,
    paired_vectors,
)
from plantgraph.qa.exp0001.report_load import CorpusInputs, CorpusScores, score_corpus
from plantgraph.qa.exp0001.report_models import (
    AG,
    CASCADE,
    CTX_HIGH,
    CYP,
    SCOPE_ALL,
    SCOPE_COMMON,
    PairedDelta,
    QuestionScore,
    Trend,
)
from plantgraph.qa.exp0009 import p2lh_render
from plantgraph.qa.exp0009.p2l_report import (
    CASCADE_POLICY,
    P2L_LADDER_IDS,
    P2L_PREFIX,
    LadderSettings,
    _policies,
    read_walls,
)
from plantgraph.qa.exp0009.p2lh_models import (
    DeadlineRow,
    P2LHReport,
    SelfCheck,
    SelfCheckVerdict,
)
from plantgraph.qa.models import Outcome

P2LH_RUNG = "H30g22"
#: the arms shown, in table order; the cascade carries its real policy name from the start
ARMS_SHOWN = (CTX_HIGH, AG, CASCADE_POLICY, CYP)
#: arm -> infix of its run folder (`L9-CTXH-<rung>`)
_RUN_INFIX = {CTX_HIGH: "CTXH", CYP: "CYP", AG: "AG"}
THREE_RUNGS = P2L_LADDER_IDS[:3]
#: the registered X1 (P2L report): full graph - cascade slope, three rungs, common families
X1_SLOPE, X1_CI_LOW, X1_CI_HIGH = -0.2974, -0.5015, -0.0920
#: the scoring cutoff and the ContextRAG question deadline, in seconds
SLOW_S = (120.0, 300.0)


@dataclass(frozen=True)
class P2LHSettings:
    """Where the report reads from and writes to."""

    ladder_root: Path  # P2L's `p2l/ladder`: corpora, questions and the P2L runs
    p2lh_runs: Path  # `p2lh/runs`: the ContextRAG run on H30g22
    out_dir: Path
    ctx_policy_dir: Path  # holds `always_ctx_high.json`
    walls_file: Path | None = None  # `p2l/walls/prompt_size.json`, for the figure's 1000-sheet mark
    rung_ids: tuple[str, ...] = P2L_LADDER_IDS
    cutoff_s: float = DEFAULT_CUTOFF_S


# ---- scoring ------------------------------------------------------------------------------------


def corpus_inputs(settings: P2LHSettings, corpus_id: str) -> CorpusInputs:
    """One rung's inputs; the ContextRAG run is P2LH's when it has one there, else P2L's."""
    p2l_runs = settings.ladder_root / "runs"
    candidates = {
        arm: p2l_runs / f"{P2L_PREFIX}-{infix}-{corpus_id}" for arm, infix in _RUN_INFIX.items()
    }
    own = settings.p2lh_runs / f"{P2L_PREFIX}-{_RUN_INFIX[CTX_HIGH]}-{corpus_id}"
    if own.is_dir():
        candidates[CTX_HIGH] = own
    return CorpusInputs(
        corpus_id=corpus_id,
        questions_root=settings.ladder_root / "questions",
        corpora_root=settings.ladder_root / "corpora",
        run_dirs={arm: path for arm, path in candidates.items() if path.is_dir()},
    )


def policies_of(ctx_policy_dir: Path) -> dict[str, CascadePolicy]:
    """P2L's policies for the four arms shown (the frozen report calls the cascade `cascade_v3`)."""
    p2l = LadderSettings(Path("."), Path("."), ctx_policy_dir)
    every = _policies(p2l)
    return {arm: every[CASCADE if arm == CASCADE_POLICY else arm] for arm in ARMS_SHOWN}


def score_rungs(settings: P2LHSettings) -> list[CorpusScores]:
    """Score every rung, with the cascade's scores filed under its real policy name."""
    policies = policies_of(settings.ctx_policy_dir)
    # the frozen scorer keys the cascade `cascade_v3`; relabel its arm so no file needs rewriting
    frozen = {(CASCADE if arm == CASCADE_POLICY else arm): p for arm, p in policies.items()}
    scored = [
        score_corpus(corpus_inputs(settings, rung), frozen, settings.cutoff_s)
        for rung in settings.rung_ids
    ]
    return sorted((_relabel(c) for c in scored), key=lambda c: c.size.n_sheets)


def _relabel(corpus: CorpusScores) -> CorpusScores:
    scores = {(CASCADE_POLICY if a == CASCADE else a): s for a, s in corpus.scores.items()}
    absent = [line.replace(CASCADE, CASCADE_POLICY) for line in corpus.absent]
    return CorpusScores(
        size=corpus.size,
        scores=scores,
        families=corpus.families,
        ctx_calls=corpus.ctx_calls,
        absent=absent,
    )


# ---- trends and deltas --------------------------------------------------------------------------


def _pair_samples(
    corpora: Sequence[CorpusScores], scope: Scope, arms: tuple[str, str]
) -> list[tuple[str, SizeSample]]:
    """(corpus id, per-question differences at log10 sheets) where both arms have scores."""
    samples = []
    for corpus in corpora:
        if arms[0] not in corpus.scores or arms[1] not in corpus.scores:
            continue
        first, second = paired_vectors(corpus.scores[arms[0]], corpus.scores[arms[1]], scope)
        if first:
            x = log10_sheets(corpus.size.n_sheets)
            samples.append(
                (corpus.size.corpus_id, SizeSample(x, accuracy_differences(first, second)))
            )
    return samples


def trend_of(corpora: Sequence[CorpusScores], scope: Scope, arms: tuple[str, str]) -> Trend | None:
    """Slope of `arms[0]` minus `arms[1]` over log10(sheets); `None` below two rungs."""
    found = _pair_samples(corpora, scope, arms)
    if len(found) < 2:
        return None
    interval = slope_interval([sample for _, sample in found], N_BOOT, SEED)
    sizes = [corpus_id for corpus_id, _ in found]
    return Trend(
        scope=SCOPE_COMMON, slope=interval.estimate, ci=interval, n_boot=N_BOOT, seed=SEED,
        sizes=sizes,
    )  # fmt: skip


def deltas_of(
    corpora: Sequence[CorpusScores], scopes: Sequence[Scope], arms: tuple[str, str]
) -> list[PairedDelta]:
    """`arms[0]` minus `arms[1]` on every rung that has both, in every scope."""
    found: list[PairedDelta | None] = []
    for corpus in corpora:
        if arms[0] not in corpus.scores or arms[1] not in corpus.scores:
            continue
        pair = (corpus.scores[arms[0]], corpus.scores[arms[1]])
        found += [build_delta(corpus.size.corpus_id, s, arms, pair) for s in scopes]
    return [d for d in found if d is not None]


def self_check(corpora: Sequence[CorpusScores], scope: Scope) -> SelfCheck:
    """Full graph - cascade over the three P2L rungs must equal the registered X1 (4 decimals)."""
    registered = [c for c in corpora if c.size.corpus_id in THREE_RUNGS]
    found = trend_of(registered, scope, (CTX_HIGH, CASCADE_POLICY))
    expected = (X1_SLOPE, X1_CI_LOW, X1_CI_HIGH)
    verdict: SelfCheckVerdict
    if found is None or len(found.sizes) < len(THREE_RUNGS):
        verdict = "NOT_RUN"
    else:
        measured = (found.slope, found.ci.ci_low, found.ci.ci_high)
        same = all(round(m, 4) == e for m, e in zip(measured, expected, strict=True))
        verdict = "PASS" if same else "FAIL"
    return SelfCheck(
        expected_slope=X1_SLOPE, expected_ci_low=X1_CI_LOW, expected_ci_high=X1_CI_HIGH,
        found=found, verdict=verdict,
    )  # fmt: skip


# ---- the deadline table -------------------------------------------------------------------------


def _slower_than(scores: Sequence[QuestionScore], limit_s: float) -> list[str]:
    return [s.qid for s in scores if s.latency_s > limit_s]


def deadline_row(corpus_id: str, arm: str, scores: Sequence[QuestionScore]) -> DeadlineRow:
    """The slow and the unanswered questions of one arm on one rung."""
    return DeadlineRow(
        corpus_id=corpus_id,
        arm=arm,
        n=len(scores),
        slow_120_ids=_slower_than(scores, SLOW_S[0]),
        slow_300_ids=_slower_than(scores, SLOW_S[1]),
        not_answered={s.qid: s.outcome.value for s in scores if s.outcome != Outcome.ANSWERED},
    )


def deadline_rows(corpora: Sequence[CorpusScores], scope: Scope) -> list[DeadlineRow]:
    """One row per rung and arm that has scores, over the scope given."""
    rows = []
    for corpus in corpora:
        for arm in ARMS_SHOWN:
            if arm in corpus.scores:
                rows.append(
                    deadline_row(corpus.size.corpus_id, arm, scope.keep(corpus.scores[arm]))
                )
    return rows


# ---- the report ---------------------------------------------------------------------------------


def _scope_named(scopes: Sequence[Scope], name: str) -> Scope:
    return next(s for s in scopes if s.name == name)


def _scope_families(
    scopes: Sequence[Scope], corpora: Sequence[CorpusScores]
) -> dict[str, list[str]]:
    seen = frozenset().union(*(c.families for c in corpora))
    return {s.name: sorted(s.families if s.families is not None else seen) for s in scopes}


def build_report(corpora: Sequence[CorpusScores], cutoff_s: float) -> P2LHReport:
    """The whole report from scored rungs (no file is read here)."""
    if not corpora:
        raise ValueError("expected at least one scored rung, found none")
    scopes = make_scopes([c.families for c in corpora])
    common, everything = _scope_named(scopes, SCOPE_COMMON), _scope_named(scopes, SCOPE_ALL)
    cells = [cell for c in corpora for cell in cells_of_corpus(c.size.corpus_id, _shown(c), scopes)]
    return P2LHReport(
        cutoff_s=cutoff_s,
        n_boot=N_BOOT,
        seed=SEED,
        rungs=[c.size.corpus_id for c in corpora],
        sizes=[c.size for c in corpora],
        scope_families=_scope_families(scopes, corpora),
        cells=cells,
        agent_deltas=deltas_of(corpora, scopes, (CTX_HIGH, AG)),
        agent_trend=trend_of(corpora, common, (CTX_HIGH, AG)),
        cascade_deltas=deltas_of(corpora, scopes, (CTX_HIGH, CASCADE_POLICY)),
        cascade_trend=trend_of(corpora, common, (CTX_HIGH, CASCADE_POLICY)),
        self_check=self_check(corpora, common),
        deadlines=deadline_rows(corpora, everything),
        absent=[line for c in corpora for line in c.absent],
    )


def _shown(corpus: CorpusScores) -> Mapping[str, Sequence[QuestionScore]]:
    return {arm: corpus.scores[arm] for arm in ARMS_SHOWN if arm in corpus.scores}


def write_p2lh_report(settings: P2LHSettings) -> tuple[P2LHReport, list[Path]]:
    """Score, build and write `report.{md,json}`, `figure.csv` and `figure_marks.csv`.

    Raises:
        ValueError: the self-check FAILED (the files are written first, so the numbers can be read).
    """
    report = build_report(score_rungs(settings), settings.cutoff_s)
    h1000 = read_walls(settings.walls_file).h1000_sheets if settings.walls_file else None
    paths = p2lh_render.write_files(report, settings.out_dir, h1000)
    if report.self_check.verdict == "FAIL":
        raise ValueError(
            "expected the three-rung full graph - cascade trend to equal the registered X1 "
            f"({X1_SLOPE} [{X1_CI_LOW}, {X1_CI_HIGH}]), found {report.self_check.found}"
        )
    return report, paths
