"""The money commands of the P2L launcher: `run-cap`, `estimate`, `project-ctx` and `spent`.

The P2L ledger counts every call file under `p2l/`; the runs of the ladder live in
`p2l/ladder/runs/<run id>/` (design `exp0009-p2l-ladder.md` sections 5 and 8).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from plantgraph.qa.exp0001.prompt_size import PromptSize
from plantgraph.qa.exp0008.ledger import audit_spent_usd, paid_usd_of_calls
from plantgraph.qa.exp0009 import launcher_p2l_commands as base
from plantgraph.qa.exp0009 import ledger, p2l_money, p2l_questions

PROMPT_SIZE_FILE = "prompt_size.json"
ESTIMATE_FILE = "estimate.json"
CTX_RUN_PREFIX = "L9-CTXH-"


def n_questions(root: Path, rung_id: str) -> int:
    """The number of questions in a rung's file after the drop."""
    path = p2l_questions.question_file_of(base.ladder_root(root), rung_id)
    return len(path.read_text(encoding="utf-8").splitlines())


def prompt_sizes_of(root: Path) -> list[PromptSize]:
    """The rows of `p2l/ladder/prompt_size.json`."""
    path = base.ladder_root(root) / PROMPT_SIZE_FILE
    return [PromptSize.model_validate(row) for row in json.loads(path.read_text(encoding="utf-8"))]


def prompt_chars_of(root: Path) -> dict[str, int]:
    """Each measured corpus's ContextRAG prompt size, from `p2l/ladder/prompt_size.json`."""
    return {row.corpus_id: row.prompt_chars for row in prompt_sizes_of(root)}


def cmd_cost_key(args: argparse.Namespace) -> None:
    """Print the dollars per question the run's arm is expected to cost on the rung."""
    print(p2l_money.COST_KEYS_USD[p2l_money.cost_key(args.arm, args.rung)])


def cmd_prompt_gate(args: argparse.Namespace) -> None:
    """Gate of P2LB: ContextRAG prompts fit the window and stay under the price step."""
    problems = p2l_money.window_problems(prompt_sizes_of(args.root), base.read_plan(args.root))
    if problems:
        raise ValueError("expected every ContextRAG prompt to fit, found: " + "; ".join(problems))
    print("every ContextRAG prompt fits the window and stays under the price step")


def cmd_run_cap(args: argparse.Namespace) -> None:
    """Print a run's cap: questions x key x 1.5, cut to both ledgers (`--run-dir`: a resume)."""
    key = p2l_money.cost_key(args.arm, args.rung)
    own = p2l_money.own_cap_usd(n_questions(args.root, args.rung), key)
    if args.run_dir is None:
        print(p2l_money.run_cap_usd(own, args.root))
    else:
        print(p2l_money.resumed_run_cap_usd(own, args.root, args.run_dir))


def cmd_estimate(args: argparse.Namespace) -> None:
    """Gate and record the re-estimate from the real question counts and prompt sizes."""
    plan = base.read_plan(args.root)
    counts = {r.corpus_id: n_questions(args.root, r.corpus_id) for r in plan.rungs}
    measured = prompt_chars_of(args.root)
    chars = {
        r.corpus_id: measured[r.corpus_id]
        for r in plan.rungs
        if r.contextrag and r.corpus_id in measured
    }  # a gap is named by `estimate`
    record = p2l_money.EstimateRecord(
        question_counts=counts,
        prompt_chars=chars,
        planned=p2l_money.estimate(plan, p2l_money.PLANNED_COUNTS),
        reestimated=p2l_money.estimate(plan, counts, chars),
        own_caps_total_usd=p2l_money.own_caps_total_usd(plan, counts),
    )
    print(
        f"estimate P2L: planned ${record.planned.total_usd:.4f}, re-estimate "
        f"${record.reestimated.total_usd:.4f} (cascade ${record.reestimated.cascade_usd:.4f}, "
        f"ContextRAG ${record.reestimated.contextrag_usd:.4f}); questions {counts}; "
        f"own caps ${record.own_caps_total_usd:.4f}; ledger ${p2l_money.P2L_LEDGER_CAP_USD:.2f}"
    )
    p2l_money.require_within_ledger(record.reestimated.total_usd)  # before anything is written
    out = args.root / "p2l" / ESTIMATE_FILE
    with out.open("x", encoding="utf-8", newline="\n") as handle:  # written once
        handle.write(record.model_dump_json(indent=2) + "\n")


def cmd_project_ctx(args: argparse.Namespace) -> None:
    """Guard before the dearest ContextRAG run: its projected spend must fit the money left."""
    ladder = base.ladder_root(args.root)
    calls = ladder / "runs" / f"{CTX_RUN_PREFIX}{args.reference}" / "calls.jsonl"
    chars = prompt_chars_of(args.root)
    projected = p2l_money.project_ctx_usd(
        n_questions(args.root, args.target),
        paid_usd_of_calls(calls),
        n_questions(args.root, args.reference),
        chars[args.target],
        chars[args.reference],
    )
    left = p2l_money.check_ctx_projection(projected, args.root)
    print(f"projected ${projected:.4f} for {args.target}, money left ${left:.4f}")


def cmd_spent(args: argparse.Namespace) -> None:
    """Print the P2L ledger, the root runs and audit ledgers, and the program line."""
    spent = p2l_money.p2l_spent_usd(args.root)
    cap = p2l_money.P2L_LEDGER_CAP_USD
    print(f"P2L ${spent:.4f} of ${cap:.2f} (left ${cap - spent:.4f})")
    print(ledger.summary(args.root))
    program = ledger.runs_spent_usd(args.root) + audit_spent_usd(args.root)
    print(f"program ${program:.4f} of ${ledger.PROGRAM_CAP_USD:.2f}")
