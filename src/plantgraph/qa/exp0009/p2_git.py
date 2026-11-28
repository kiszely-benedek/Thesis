"""The few git questions stage P2's readiness and freeze ask (kept apart so the rules stay pure)."""

from __future__ import annotations

import subprocess
from collections.abc import Sequence


def _git(*args: str) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, check=False)  # noqa: S603, S607
    if done.returncode != 0:
        raise RuntimeError(
            f"expected `git {' '.join(args)}` to succeed, found: {done.stderr.strip()}"
        )
    return done.stdout


def head_commit() -> str:
    """The 40-hex commit HEAD points at."""
    return _git("rev-parse", "HEAD").strip()


def porcelain(paths: Sequence[str]) -> str:
    """`git status --porcelain` over `paths` (untracked files included); empty when clean."""
    return _git("status", "--porcelain", "--", *paths)


def changed_between(commit: str, paths: Sequence[str]) -> tuple[str, ...]:
    """Files under `paths` that differ between `commit` and HEAD."""
    return tuple(_git("diff", "--name-only", commit, "HEAD", "--", *paths).split())


def tracked_files(paths: Sequence[str]) -> list[str]:
    """Files git tracks under `paths` (a path with nothing tracked adds nothing)."""
    return _git("ls-files", "--", *paths).split()
