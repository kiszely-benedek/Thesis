"""The Markdown of `summary.md`: plain tables over a `P2Summary` (design §9)."""

from __future__ import annotations

from plantgraph.qa.cascade.report_table import table
from plantgraph.qa.exp0009.p2_summary_models import (
    ArmLine,
    ClaimLine,
    D4Line,
    P2Summary,
    SpendLine,
)


def _r3(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def _r4(value: float) -> str:
    return f"{value:.4f}"


def _interval(estimate: float, low: float, high: float) -> str:
    return f"{_r3(estimate)} [{_r3(low)}, {_r3(high)}]"


def _arm_row(a: ArmLine) -> list[str]:
    return [a.label, str(a.n), str(a.n_correct), _interval(a.accuracy, a.ci_low, a.ci_high),
            _r4(a.spend_usd)]  # fmt: skip


def _claim_row(c: ClaimLine) -> list[str]:
    verdict = "PASS" if c.passed else "FAIL"
    return [c.claim, c.description, _interval(c.difference, c.ci_low, c.ci_high), c.rule, verdict]


def _d4_row(d: D4Line) -> list[str]:
    return [d.v_id, str(d.n_calls), _r4(d.cost_usd), _r3(d.parse_failure_rate),
            _r3(d.latency_p50_s), _r3(d.latency_p95_s)]  # fmt: skip


def _spend_row(s: SpendLine) -> list[str]:
    return [s.step, _r4(s.spent_usd), f"{s.ceiling_usd:.2f}"]


def _identity_section(s: P2Summary) -> list[str]:
    groups = [[g.group, g.arm, f"{g.n_correct}/{g.n}", _r3(g.n_correct / g.n if g.n else None)]
              for g in s.groups]  # fmt: skip
    return [
        "## 1. Identity arm: accuracy and the claims E1-E4", "",
        f"{s.n_questions} scored questions per arm over {s.n_plants} plants.", "",
        *table(["Arm", "n", "correct", "acc@120 [95% CI]", "New spend USD"],
               [_arm_row(a) for a in s.arms]),
        *table(["Claim", "Difference", "Estimate [95% CI]", "Pass if", "Verdict"],
               [_claim_row(c) for c in s.claims]),
        "Exposed and unexposed questions (correct/n):", "",
        *table(["Group", "Arm", "correct/n", "accuracy"], groups),
    ]  # fmt: skip


def _decider_section(s: P2Summary) -> list[str]:
    corpora = [[c.v_id, str(c.n_candidates), _r3(c.i0)] for c in s.corpora]
    deciders = [[d.v_id, d.decider, _r3(d.precision), _r3(d.recall), _r3(d.f1)]
                for d in s.deciders]  # fmt: skip
    return [
        "## 2. The deciders (descriptive, no verdict)", "",
        *table(["V corpus", "Candidate pairs", "I0 (blocking completeness)"], corpora),
        *table(["V corpus", "Decider", "Precision", "Recall", "F1"], deciders),
        *table(["V corpus", "D4 calls", "D4 spend USD", "Parse failure rate", "p50 s", "p95 s"],
               [_d4_row(d) for d in s.d4]),
    ]  # fmt: skip


def _version_section(s: P2Summary) -> list[str]:
    rows = [[v.label, _r3(v.v21), _r3(v.v22), _r3(v.difference)] for v in s.versions]
    return [
        "## 3. v2.1 against v2.2 (unpaired, descriptive; no new bootstrap)",
        "",
        *table(["Arm", "v2.1 (EXP-0008)", "v2.2 (P2)", "v2.2 - v2.1"], rows),
    ]


def _spend_section(s: P2Summary) -> list[str]:
    raises = [[r.step, f"{r.to_usd:.2f}", r.at, r.reason] for r in s.raises]
    times = [[t.stage, f"{t.hours:.2f}"] for t in s.stage_times]
    return [
        "## 4. Spend and machine time", "",
        *table(["Step", "Spent USD", "Ceiling USD"], [_spend_row(x) for x in s.steps]),
        f"P2 ledger: ${_r4(s.ledger_spent_usd)} of ${s.ledger_cap_usd:.2f}.", "",
        f"Whole-root ledger (includes P2): {s.whole_root_ledger_line}", "",
        "Ceiling raises:", "",
        *(table(["Step", "To USD", "At", "Reason"], raises) if raises else ["none", ""]),
        *table(["Stage", "Hours"], times),
    ]  # fmt: skip


def render_summary(s: P2Summary) -> str:
    """The whole summary as Markdown."""
    lines = [
        "# EXP-0009 stage P2: identity arm summary", "",
        s.banner, "", s.ladder_line, "",
        *_identity_section(s), *_decider_section(s), *_version_section(s), *_spend_section(s),
    ]  # fmt: skip
    return "\n".join(lines)
