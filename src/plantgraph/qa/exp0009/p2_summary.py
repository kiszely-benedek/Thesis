"""Build `reports/p2/summary.{md,json}`: the identity report, the deciders, spend and time (§9).

Everything is read from files by `model_validate_json`, never parsed back out of Markdown. The
builder takes its inputs as arguments, so a test can stand EXP-0008's report and score files in
for P2's. The rendering is in `p2_summary_render`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path

from plantgraph.exp0004 import storage
from plantgraph.exp0004.deciders import DeciderRun
from plantgraph.exp0004.e2e_report_models import ArmRow, E2EReport
from plantgraph.exp0004.scoring import DeciderScore, ScoreFile
from plantgraph.qa.exp0009 import ledger as program_ledger
from plantgraph.qa.exp0009 import p2_caps, p2_ledger
from plantgraph.qa.exp0009.p2_summary_models import (
    BANNER,
    DEFERRED_LADDER_LINE,
    ArmLine,
    ClaimLine,
    CorpusLine,
    D4Line,
    DeciderLine,
    GroupLine,
    P2Summary,
    RaiseLine,
    SpendLine,
    StageTime,
    VersionLine,
)

_EVENT = re.compile(r"^=== (\S+) (\S+) (START|DONE) (\S+)")


def _arm_line(row: ArmRow) -> ArmLine:
    return ArmLine(
        label=row.label, n=row.n, n_correct=row.n_correct, accuracy=row.accuracy.estimate,
        ci_low=row.accuracy.ci_low, ci_high=row.accuracy.ci_high, spend_usd=row.spend_usd,
    )  # fmt: skip


def _claim_lines(report: E2EReport) -> list[ClaimLine]:
    return [
        ClaimLine(
            claim=c.claim,
            description=c.description,
            difference=c.difference.mean,
            ci_low=c.difference.ci_low,
            ci_high=c.difference.ci_high,
            rule=c.rule,
            passed=c.passed,
        )  # fmt: skip
        for c in report.claims
    ]


def version_lines(v22: E2EReport, v21: E2EReport) -> list[VersionLine]:
    """Each arm's accuracy on the v2.1 and the v2.2 plants, side by side (no new bootstrap)."""
    old = {a.label: a.accuracy.estimate for a in v21.arms}
    return [
        VersionLine(
            label=a.label,
            v21=old[a.label],
            v22=a.accuracy.estimate,
            difference=a.accuracy.estimate - old[a.label],
        )  # fmt: skip
        for a in v22.arms
        if a.label in old
    ]


def _corpus_line(directory: Path, v_id: str) -> CorpusLine:
    document = json.loads(storage.corpus_path(directory).read_text(encoding="utf-8"))
    blocking = document["description"]["blocking"]
    return CorpusLine(
        v_id=v_id, n_candidates=blocking["n_candidates"], i0=blocking["pair_completeness"]
    )


def _decider_line(v_id: str, score: DeciderScore) -> DeciderLine:
    prf = score.subsets["all"].prf
    return DeciderLine(
        v_id=v_id, decider=score.decider, precision=prf.precision, recall=prf.recall, f1=prf.f1
    )


def _d4_line(directory: Path, v_id: str) -> D4Line | None:
    path = storage.decision_path(directory, "d4")
    if not path.is_file():
        return None
    llm = storage.read_model(path, DeciderRun).llm
    if llm is None:
        return None
    return D4Line(
        v_id=v_id, n_calls=llm.n_calls, cost_usd=llm.cost_usd_spent,
        parse_failure_rate=llm.parse_failure_rate, latency_p50_s=llm.latency_p50_s,
        latency_p95_s=llm.latency_p95_s,
    )  # fmt: skip


def decider_facts(
    directories: Sequence[Path],
) -> tuple[list[CorpusLine], list[DeciderLine], list[D4Line]]:
    """The corpus, decider and D4 tables, read from each V folder's JSON files."""
    corpora, deciders, d4 = [], [], []
    for directory in directories:
        v_id = directory.name
        corpora.append(_corpus_line(directory, v_id))
        score = storage.read_model(storage.score_path(directory), ScoreFile)
        deciders += [_decider_line(v_id, s) for s in score.deciders]
        line = _d4_line(directory, v_id)
        if line is not None:
            d4.append(line)
    return corpora, deciders, d4


def stage_hours(log_text: str) -> dict[str, float]:
    """Machine hours per stage: each DONE line minus the latest START of the same stage."""
    started: dict[str, datetime] = {}
    hours: dict[str, float] = {}
    for line in log_text.splitlines():
        match = _EVENT.match(line)
        if match is None or match.group(2) != match.group(4):
            continue  # a stage's own START/DONE names the stage twice; run START lines differ
        stamp = datetime.fromisoformat(match.group(1).replace("Z", "+00:00"))
        stage = match.group(2)
        if match.group(3) == "START":
            started[stage] = stamp
        elif stage in started:
            hours[stage] = (
                hours.get(stage, 0.0) + (stamp - started.pop(stage)).total_seconds() / 3600
            )
    return hours


def _spend_lines(state_dir: Path, step_dirs: Mapping[str, Path]) -> list[SpendLine]:
    ceilings = p2_caps.effective_ceilings(state_dir)
    return [
        SpendLine(step=s, spent_usd=p2_ledger.spent_usd(d), ceiling_usd=ceilings[s])
        for s, d in step_dirs.items()
    ]


def build_p2_summary(
    *,
    identity: E2EReport,
    v21: E2EReport,
    decider_dirs: Sequence[Path],
    ledger_root: Path,
    step_dirs: Mapping[str, Path],
    state_dir: Path,
    log_text: str,
    whole_root: Path,
    ledger_cap_usd: float,
) -> P2Summary:
    """Gather every table of the summary from already-read reports and the folders of P2."""
    corpora, deciders, d4 = decider_facts(decider_dirs)
    state = p2_caps.read_state(state_dir)
    return P2Summary(
        banner=BANNER,
        ladder_line=DEFERRED_LADDER_LINE,
        n_questions=identity.n_questions,
        n_plants=identity.n_plants,
        arms=[_arm_line(a) for a in identity.arms],
        claims=_claim_lines(identity),
        groups=[GroupLine(**g.model_dump()) for g in identity.exposure],
        corpora=corpora,
        deciders=deciders,
        d4=d4,
        versions=version_lines(identity, v21),
        steps=_spend_lines(state_dir, step_dirs),
        ledger_spent_usd=p2_ledger.spent_usd(ledger_root),
        ledger_cap_usd=ledger_cap_usd,
        whole_root_ledger_line=program_ledger.summary(whole_root),
        raises=[RaiseLine(**r.model_dump()) for r in state.raises],
        stage_times=[StageTime(stage=s, hours=h) for s, h in sorted(stage_hours(log_text).items())],
    )
