"""The free-path commands of the P2L launcher: plan, rung list, build, question drop, common scope.

Each command takes the parsed arguments, prints what the shell needs on stdout and signals failure
by raising; `launcher_p2l.main` turns a raised error into `ERROR: <message>` and exit code 1.
Folder names follow design `exp0009-p2l-ladder.md` §5.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.ingest.seed_plan import load_seed_plan
from plantgraph.qa.exp0009 import p2l_build, p2l_plan, p2l_questions


def plan_path(root: Path) -> Path:
    """`prereg/plan_p2l.json`."""
    return root / "prereg" / p2l_plan.PLAN_P2L_FILE


def ladder_root(root: Path) -> Path:
    """`p2l/ladder`, at once the build, load and report root."""
    return root / "p2l" / "ladder"


def read_plan(root: Path) -> p2l_plan.P2LPlan:
    """The written plan."""
    return p2l_plan.read_p2l_plan(plan_path(root))


def cmd_p2l_plan(args: argparse.Namespace) -> None:
    """Write `plan_p2l.json` once (or, with `--check`, require it to equal the recomputed plan)."""
    prereg = args.root / "prereg"
    plan = p2l_plan.build_p2l_plan(prereg / "seeds.json", prereg / "plan.json")
    if args.check:
        p2l_plan.check_p2l_plan(plan_path(args.root), plan)
        print(f"plan_p2l.json matches the recomputed plan ({len(plan.rungs)} rungs)")
        return
    p2l_plan.write_p2l_plan(plan_path(args.root), plan)
    for rung in plan.rungs:
        print(rung.corpus_id, rung.seed, rung.n_units, rung.predicted_sheets)


def cmd_rung_list(args: argparse.Namespace) -> None:
    """Print the rung ids, ascending, one per line (`--contextrag`: only the ContextRAG rungs)."""
    for rung in read_plan(args.root).rungs:
        if rung.contextrag or not args.contextrag:
            print(rung.corpus_id)


def cmd_wall_plants(args: argparse.Namespace) -> None:
    """Print the two sealed plants whose prompt sizes X5 reads (R11), one id per line."""
    print("\n".join(read_plan(args.root).wall_plants))


def cmd_ladder_build(args: argparse.Namespace) -> None:
    """Build one rung and run its gates; any failed gate is an error."""
    rung = read_plan(args.root).rung(args.rung)
    seeds = load_seed_plan(args.root / "prereg" / "seeds.json")
    gates = p2l_build.build_rung(rung, ladder_root(args.root), seeds)
    print(f"{rung.corpus_id}: {rung.predicted_sheets} sheets, {len(gates.results)} gates")
    if not gates.passed:
        raise ValueError(f"expected every build gate to pass on {rung.corpus_id}, found "
                         + "; ".join(gates.failures()))  # fmt: skip


def cmd_ladder_drop(args: argparse.Namespace) -> None:
    """Drop the unavailable families from `qsel/<id>`, writing `questions/<id>`."""
    root = ladder_root(args.root)
    source = root / "qsel" / args.rung / "questions.jsonl"
    counts = p2l_questions.drop_unavailable(source, root / "questions" / args.rung)
    out = p2l_questions.question_file_of(root, args.rung)
    p2l_questions.require_lines_from(source, out)
    print(f"{args.rung}: kept {counts.n_kept}, dropped {sum(counts.dropped.values())}")
    print(f"dropped by family: {counts.dropped}")


def cmd_ladder_common(args: argparse.Namespace) -> None:
    """Print X1's common-family scope over the ContextRAG rungs; an empty scope is an error."""
    root = ladder_root(args.root)
    ids = [r.corpus_id for r in read_plan(args.root).rungs if r.contextrag]
    files = [p2l_questions.question_file_of(root, rung_id) for rung_id in ids]
    common = p2l_questions.common_families(files)
    if not common:
        raise ValueError(f"expected families shared by the rungs {ids}, found none")
    print(f"common families ({len(common)}): {sorted(common)}")
    for rung_id, path in zip(ids, files, strict=True):
        print(f"{rung_id}: {p2l_questions.count_in(path, common)} common questions")
