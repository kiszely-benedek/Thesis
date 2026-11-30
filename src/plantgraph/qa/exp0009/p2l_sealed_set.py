"""`python -m plantgraph.qa.exp0009.p2l_sealed_set`: the frozen question-set CLI, for ladder ids.

The frozen `plantgraph.qa.questions.sealed_set` accepts only corpus ids like `H100g21p1`, so it
refuses the ladder plants `H1g22 ... H30g22` (ADR-0072, amendment of 2026-11-30). This wrapper is a
copy of its `main` with one difference: the id check. Every other step is a call to the same frozen
function with the same parameters, which a byte-identity test proves.

The new check is stricter than the old pattern. It accepts only the ids of `plan_p2l.json`, whose
seeds are drawn test seeds, so held-out question families are still never drawn on a dev corpus.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.benchmark.v2.config import GeneratorConfigV2
from plantgraph.qa.corpus import load_corpus_artifacts
from plantgraph.qa.exp0009.p2l_plan import P2LPlan, read_p2l_plan
from plantgraph.qa.questions.availability import BinTargets
from plantgraph.qa.questions.cli import write_question_set
from plantgraph.qa.questions.sealed_set import (
    build_availability,
    build_pool,
    sample_sealed_set,
    write_sealed_set,
)


def require_ladder_corpus(corpus_id: str, plan: P2LPlan) -> None:
    """Refuse any id that is not a rung of the ladder plan.

    Raises:
        ValueError: `corpus_id` is not one of the plan's rungs.
    """
    ids = [rung.corpus_id for rung in plan.rungs]
    if corpus_id not in ids:
        raise ValueError(
            f"expected a ladder corpus id from plan_p2l.json {ids}, found {corpus_id!r}"
        )


def read_plan(path: Path) -> P2LPlan:
    """Read `plan_p2l.json`, turning any failure into a message that names the file.

    Raises:
        ValueError: the file is missing, unreadable or not a ladder plan.
    """
    try:
        return read_p2l_plan(path)
    except (OSError, ValueError) as error:  # a bad JSON body is a pydantic ValueError
        raise ValueError(f"expected a readable ladder plan at {path}, found: {error}") from error


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """The frozen CLI's arguments, plus `--plan`."""
    parser = argparse.ArgumentParser(prog="python -m plantgraph.qa.exp0009.p2l_sealed_set")
    parser.add_argument("--corpus-id", required=True, help="a ladder id such as H3g22")
    parser.add_argument("--plan", required=True, type=Path, help="prereg/plan_p2l.json")
    parser.add_argument("--ingest-json", required=True, type=Path)
    parser.add_argument("--seed", required=True, type=int, help="seed of the candidate pool")
    parser.add_argument("--n-per-bin", required=True, type=int)
    parser.add_argument("--n-unanswerable", required=True, type=int)
    parser.add_argument("--n-per-family", required=True, type=int)
    parser.add_argument("--n-per-wording", required=True, type=int)
    parser.add_argument(
        "--sample-seed", required=True, type=int, help="seed of the per-family draw"
    )
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--pool-out", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Build the pool, draw the sealed set, write both: the frozen `main` with the ladder check."""
    args = _parse_args(argv)
    require_ladder_corpus(args.corpus_id, read_plan(args.plan))  # the only changed line
    artifacts = load_corpus_artifacts(args.corpus_id, args.ingest_json)
    targets = BinTargets(per_bin=args.n_per_bin, unanswerable=args.n_unanswerable)
    pool, report = build_pool(artifacts, targets, args.seed)
    write_question_set(args.pool_out, pool, report)
    is_v2 = isinstance(artifacts.generator_config, GeneratorConfigV2)
    sealed = sample_sealed_set(
        pool, args.n_per_family, args.n_per_wording, args.sample_seed, v2=is_v2
    )
    availability = build_availability(
        sealed,
        report,
        n_per_family=args.n_per_family,
        n_per_wording=args.n_per_wording,
        sample_seed=args.sample_seed,
    )
    questions_path, _, _ = write_sealed_set(args.out, sealed, availability)
    print(f"wrote {len(sealed.questions)} questions to {questions_path}")
    for family, reason in sealed.dropped.items():
        print(f"dropped {family.value}: {reason}")


if __name__ == "__main__":
    main()
