"""`python -m plantgraph.qa.exp0009.launcher_p2l <command>`: the helpers of `run_p2l.sh`.

Stage P2L runs the ladder (design `exp0009-p2l-ladder.md`). The shell scripts sequence work;
every decision that needs arithmetic, hashing or parsing is a command here, so it has a test.
This part holds the free path: plan, rung list, build, question drop and common scope. A failing
command prints `ERROR: <what was expected, found>` on stderr and exits 1.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from plantgraph.qa.exp0009 import launcher_p2l_commands as c

ROOT = Path("data/runs/exp0009")
Handler = Callable[[argparse.Namespace], None]
type Sub = argparse._SubParsersAction[argparse.ArgumentParser]


def _add(sub: Sub, name: str, handler: Handler) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=(handler.__doc__ or "").split("\n")[0])
    parser.set_defaults(handler=handler)
    parser.add_argument("--root", type=Path, default=ROOT)
    return parser


def _free_path(sub: Sub) -> None:
    p = _add(sub, "p2l-plan", c.cmd_p2l_plan)
    p.add_argument("--check", action="store_true", help="compare with the written file")
    p = _add(sub, "rung-list", c.cmd_rung_list)
    p.add_argument("--contextrag", action="store_true", help="only the ContextRAG rungs")
    for name, handler in (("ladder-build", c.cmd_ladder_build), ("ladder-drop", c.cmd_ladder_drop)):
        _add(sub, name, handler).add_argument("--rung", required=True, help="e.g. H3g22")
    _add(sub, "ladder-common", c.cmd_ladder_common)


def build_parser() -> argparse.ArgumentParser:
    """The command-line parser (exposed for the tests)."""
    parser = argparse.ArgumentParser(
        prog="python -m plantgraph.qa.exp0009.launcher_p2l", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _free_path(sub)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; print a failure as `ERROR: ...` and return 1."""
    args = build_parser().parse_args(argv)
    try:
        args.handler(args)
    except (ValueError, KeyError, FileNotFoundError, FileExistsError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
