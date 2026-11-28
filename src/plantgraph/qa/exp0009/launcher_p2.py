"""`python -m plantgraph.qa.exp0009.launcher_p2 <command>`: the helpers of `run_p2.sh`.

Stage P2 runs the identity arm only (design `exp0009-p2-launcher.md`). The shell scripts sequence
work; every decision that needs arithmetic, hashing or parsing is a command here, so it has a test.
Commands the P1 launcher already has (`balance`, `state-write`, `replay-compare`, ...) stay on
`plantgraph.qa.exp0009.launcher`. A failing command prints `ERROR: <what was expected, found>` on
stderr and exits 1.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from plantgraph.exp0004.d4_cli import add_llm_arguments
from plantgraph.llm.models import CacheMiss
from plantgraph.qa.exp0009 import launcher_p2_commands as c
from plantgraph.qa.harness.spend_cap import SpendCapReached

ROOT = Path("data/runs/exp0009")
ARMS = ("d0", "d2", "d4")
Handler = Callable[[argparse.Namespace], None]
type Sub = argparse._SubParsersAction[argparse.ArgumentParser]


def _add(sub: Sub, name: str, handler: Handler) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=(handler.__doc__ or "").split("\n")[0])
    parser.set_defaults(handler=handler)
    parser.add_argument("--root", type=Path, default=ROOT)
    return parser


def _v_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--v", required=True, help="the V corpus, e.g. H1000g22p1V")


def _identity(sub: Sub) -> None:
    p = _add(sub, "p2-plan", c.cmd_p2_plan)
    p.add_argument("--check", action="store_true", help="compare with the written file")
    _v_option(_add(sub, "identity-build", c.cmd_identity_build))
    p = _add(sub, "identity-decide-free", c.cmd_identity_decide_free)
    _v_option(p)
    p.add_argument("--taus", type=Path, required=True, help="EXP-0008's taus.json (inputs_p2/)")
    p = _add(sub, "identity-decide-d4", c.cmd_identity_decide_d4)
    _v_option(p)
    add_llm_arguments(p)
    p = _add(sub, "identity-source", c.cmd_identity_source)
    p.add_argument("--plant", required=True, help="the sealed plant, e.g. H1000g22p1")
    p = _add(sub, "load-v", c.cmd_load_v)
    _v_option(p)
    p.add_argument("--arm", choices=ARMS, required=True)
    p.add_argument("--no-neo4j", action="store_true", help="write the files only (tests, smoke)")


def build_parser() -> argparse.ArgumentParser:
    """The command-line parser (exposed for the tests)."""
    parser = argparse.ArgumentParser(
        prog="python -m plantgraph.qa.exp0009.launcher_p2", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _identity(sub)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; print a failure as `ERROR: ...` and return 1."""
    args = build_parser().parse_args(argv)
    try:
        args.handler(args)
    except (
        ValueError, KeyError, FileNotFoundError, FileExistsError, RuntimeError,
        CacheMiss, SpendCapReached,
    ) as error:  # fmt: skip
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
