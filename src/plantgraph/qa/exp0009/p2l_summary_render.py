"""The Markdown of `summary.md`: plain tables over a `P2LSummary`."""

from __future__ import annotations

from plantgraph.qa.cascade.report_table import table
from plantgraph.qa.exp0009.p2l_summary_models import P2LSummary, RungLine, VersionRung

MISSING = "n/a"  # an arm with no run on that rung


def _num(value: float | None, digits: int) -> str:
    return MISSING if value is None else f"{value:.{digits}f}"


def _count(value: int | None) -> str:
    return MISSING if value is None else str(value)


def _rung_row(r: RungLine) -> list[str]:
    return [
        r.corpus_id, str(r.sheets), str(r.n_all), str(r.n_common),
        _num(r.acc_contextrag, 3), _num(r.acc_cascade, 3), _num(r.acc_agent, 3),
        _num(r.acc_cypher, 3), _num(r.cost_contextrag_usd, 5), _num(r.cost_cascade_usd, 5),
        _num(r.cost_ratio, 2), _num(r.latency_ratio, 2), _count(r.prompt_chars),
        _count(r.prompt_tokens),
    ]  # fmt: skip


def _rung_section(s: P2LSummary) -> list[str]:
    header = ["Rung", "Sheets", "n all", "n common", "acc ContextRAG", "acc cascade",
              "acc agent", "acc Cypher", "$/q ContextRAG", "$/q cascade", "$/q ratio",
              "latency ratio", "prompt chars", "prompt tokens"]  # fmt: skip
    return [
        "## 1. The rungs", "",
        "Accuracy is acc@120 on the common-family scope; cost, latency and n all are on the "
        "all-families scope. Ratios are ContextRAG over the cascade.", "",
        *table(header, [_rung_row(r) for r in s.rungs]),
    ]  # fmt: skip


def _claim_section(s: P2LSummary) -> list[str]:
    rows = [[c.id, c.verdict, c.value] for c in s.claims]
    return ["## 2. The claims X1-X6", "", *table(["Claim", "Verdict", "Value"], rows)]


def _version_row(v: VersionRung) -> list[str]:
    return [
        f"{v.corpus_id_v21} ({v.sheets_v21} sheets)", f"{v.corpus_id_v22} ({v.sheets_v22} sheets)",
        _num(v.acc_contextrag_v21, 3), _num(v.acc_contextrag_v22, 3),
        _num(v.acc_cascade_v21, 3), _num(v.acc_cascade_v22, 3),
    ]  # fmt: skip


def _version_section(s: P2LSummary) -> list[str]:
    header = ["v2.1 rung", "v2.2 rung", "ContextRAG v2.1", "ContextRAG v2.2", "cascade v2.1",
              "cascade v2.2"]  # fmt: skip
    claims = [[c.id, c.verdict_v21, c.verdict_v22] for c in s.version_claims]
    return [
        "## 3. v2.1 (EXP-0008) against v2.2", "",
        "Unpaired and descriptive: different plants, different questions.", "",
        *table(header, [_version_row(v) for v in s.versions]),
        *table(["Claim", "v2.1 verdict", "v2.2 verdict"], claims),
    ]  # fmt: skip


def _money_section(s: P2LSummary) -> list[str]:
    estimate = [
        ["Planned estimate", _num(s.planned_usd, 4)],
        ["Re-estimate from the real inputs", _num(s.reestimated_usd, 4)],
        ["Spent (P2L ledger)", _num(s.p2l_spent_usd, 4)],
        ["P2L ledger cap", _num(s.p2l_cap_usd, 2)],
    ]
    return [
        "## 4. Money", "",
        *table(["Item", "USD"], estimate),
        *table(["Run", "Spent USD"], [[r.run, _num(r.spent_usd, 4)] for r in s.runs]),
        s.ledger_line, "", s.program_line, "",
    ]  # fmt: skip


def _time_section(s: P2LSummary) -> list[str]:
    rows = [[t.stage, _num(t.hours, 2)] for t in s.stage_times]
    return ["## 5. Machine time", "", *table(["Stage", "Hours"], rows)]


def render_summary(s: P2LSummary) -> str:
    """The whole summary as one Markdown document."""
    parts = [
        "# EXP-0009 P2L: ladder summary", "", s.banner, "",
        *_rung_section(s), *_claim_section(s), *_version_section(s),
        *_money_section(s), *_time_section(s),
    ]  # fmt: skip
    return "\n".join(parts).rstrip("\n")
