"""The identity-arm commands of the P2 launcher: plan, build, decide, source files, V load (T18a).

Each command is a small function that takes the parsed arguments, prints what the shell needs on
stdout and signals failure by raising; `launcher_p2.main` turns a raised error into
`ERROR: <message>` on stderr and exit code 1. Folder names follow design §5.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from plantgraph.exp0004 import storage
from plantgraph.exp0004.d4_cli import options_from
from plantgraph.qa.exp0009 import identity_commands, identity_source, p2_load, p2_plan
from plantgraph.qa.exp0009.identity_corpus import CorpusSpecV22, corpus_spec_v22
from plantgraph.qa.exp0009.plan import Exp0009Plan
from plantgraph.store.neo4j_settings import Neo4jSettings, from_env

#: gate I0 (EXP-0008 `m4_test_plants.sh`): blocking must keep this share of the true pairs
I0_MIN_COMPLETENESS = 0.99
TAUS_FILE = Path("inputs_p2") / "taus.json"
D10_FILE = "D10.sha256"


def plan_path(root: Path) -> Path:
    """`prereg/plan_p2.json`."""
    return root / "prereg" / p2_plan.PLAN_P2_FILE


def deciders_dir(root: Path, v_id: str) -> Path:
    """The folder of one V corpus's deciders: `p2/identity/deciders/<V>`."""
    return root / "p2" / "identity" / "deciders" / v_id


def arm_dir(root: Path, arm: str) -> Path:
    """The folder of one arm's end-to-end runs: `p2/identity/e2e/<arm>`."""
    return root / "p2" / "identity" / "e2e" / arm


def corpus_spec_of(root: Path, v_id: str) -> CorpusSpecV22:
    """The spec of V corpus `v_id`, from `plan_p2.json` and the sealed plant in `plan.json`."""
    identity = p2_plan.read_p2_plan(plan_path(root)).spec_of(v_id)
    plan_json = (root / "prereg" / "plan.json").read_text(encoding="utf-8")
    plant = Exp0009Plan.model_validate_json(plan_json).plant(identity.plant_id)
    return corpus_spec_v22(identity, plant)


def cmd_p2_plan(args: argparse.Namespace) -> None:
    """Write `plan_p2.json` once (or, with `--check`, require it to equal the recomputed plan)."""
    plan = p2_plan.build_p2_plan(args.root, args.root / TAUS_FILE)
    if args.check:
        p2_plan.check_p2_plan(plan_path(args.root), plan)
        print(f"plan_p2.json matches the recomputed plan ({len(plan.identity)} V corpora)")
        return
    p2_plan.write_p2_plan(plan_path(args.root), plan)
    for spec in plan.identity:
        print(spec.v_id, spec.seed, spec.n_units)
    print(f"headline_n {plan.headline_n}")


def cmd_identity_build(args: argparse.Namespace) -> None:
    """Build one V corpus's `corpus.json` and `pairs.json`; fail gate I0 below 0.99."""
    corpus_file = identity_commands.build(
        corpus_spec_of(args.root, args.v), deciders_dir(args.root, args.v)
    )
    blocking = corpus_file.description.blocking
    print(f"{args.v}: {blocking.n_candidates} candidates, I0 {blocking.pair_completeness}")
    if blocking.pair_completeness is None or blocking.pair_completeness < I0_MIN_COMPLETENESS:
        raise ValueError(
            f"expected gate I0 (blocking completeness) >= {I0_MIN_COMPLETENESS} on {args.v}, "
            f"found {blocking.pair_completeness}"
        )


def cmd_identity_decide_free(args: argparse.Namespace) -> None:
    """Run the deciders d0, d1 and d2 on one rebuild of the V corpus."""
    runs = identity_commands.decide_free(deciders_dir(args.root, args.v), args.taus)
    for decider_id, run in runs.items():
        print(f"{args.v} {decider_id}: {len(run.link_set.links)} links, F1 {run.pair_level.f1}")


def cmd_identity_decide_d4(args: argparse.Namespace) -> None:
    """Run D4 (the model) on the V corpus; without `--allow-paid-calls`, from cache only."""
    run = identity_commands.decide_d4(deciders_dir(args.root, args.v), options_from(args))
    print(run.model_dump_json(include={"pair_level", "llm"}, indent=1))


def cmd_identity_source(args: argparse.Namespace) -> None:
    """Write the plant's R-only question file; require the planned headline count."""
    path = identity_source.identity_source(args.root, args.plant, args.root / D10_FILE)
    planned = p2_plan.read_p2_plan(plan_path(args.root)).headline_n
    found = identity_source.headline_count(args.root, args.plant)
    if found != planned:
        raise ValueError(f"expected {planned} headline questions for {args.plant}, found {found}")
    print(f"{path}: {identity_source.EXPECTED_R_COUNT} questions, headline {found}")


def _settings() -> Neo4jSettings:
    settings = from_env()
    if settings is None:
        raise ValueError("expected NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD, found them unset")
    return settings


def cmd_load_v(args: argparse.Namespace) -> None:
    """Wipe the database and load V corpus `--v` with the links of `--arm` (`--no-neo4j`: files)."""
    spec = corpus_spec_of(args.root, args.v)
    links = storage.links_path(deciders_dir(args.root, args.v), args.arm)
    sealed = args.root / "corpora" / args.v.removesuffix(p2_plan.V_SUFFIX) / "ingest.json"
    settings = None if args.no_neo4j else _settings()
    print(p2_load.load_v(arm_dir(args.root, args.arm), spec, links, sealed, settings))
