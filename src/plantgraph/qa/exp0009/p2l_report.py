"""The ladder report of stage P2L: the frozen EXP-0001 report with this stage's settings.

`exp0001.report_cli.report_command` hard-codes its titles and policy folders and is frozen, so
this is a small copy of it (design `exp0009-p2l-ladder.md` section 5). The scoring, the claims
X1-X6 and the file writing are the frozen functions; only the settings differ. A run folder that
is not there is listed as absent in the report, so a partial report (no ContextRAG yet) renders.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from plantgraph.qa.cascade.evaluate import DEFAULT_CUTOFF_S
from plantgraph.qa.cascade.models import CascadePolicy
from plantgraph.qa.cascade.policy import (
    V2T_POLICIES_DIR,
    V2T_REFERENCES_DIR,
    load_policies,
    load_policy,
)
from plantgraph.qa.exp0001.prompt_size import PromptSize
from plantgraph.qa.exp0001.report import build_ladder_report
from plantgraph.qa.exp0001.report_claims import V2_EDITION, WallSettings
from plantgraph.qa.exp0001.report_load import CorpusInputs, score_corpus
from plantgraph.qa.exp0001.report_models import AG, CASCADE, CTX_HIGH, CTX_LOW, CYP, LadderReport
from plantgraph.qa.exp0001.report_render import write_report

P2L_TITLE = "EXP-0009 P2L ladder report (v2.2 plants)"
P2L_PREFIX = "L9"  # the run folders are `L9-CTXH-<id>`, `L9-CYP-<id>`, `L9-AG-<id>`
P2L_LADDER_IDS = ("H1g22", "H3g22", "H10g22", "H30g22")
#: arm -> infix of its run folder name
_RUN_INFIX = {CTX_HIGH: "CTXH", CTX_LOW: "CTXL", CYP: "CYP", AG: "AG"}
#: the report keys the cascade `cascade_v3`; the written files are relabelled to the real policy
CASCADE_POLICY = "cascade_v4_iso"
NO_WALL_SHEETS = 1001  # the figure's "does not fit" mark when no walls file is given


@dataclass(frozen=True)
class Walls:
    """The big corpora ContextRAG cannot be called on, for X5 and the figure's last mark."""

    big_prompts: tuple[tuple[str, int], ...]  # (corpus id, prompt chars)
    h1000_sheets: int


@dataclass(frozen=True)
class LadderSettings:
    """Where the report reads from and writes to, and which runs it looks for."""

    ladder_root: Path  # holds `corpora/`, `questions/` and `runs/`
    out_dir: Path
    ctx_policy_dir: Path  # holds `always_ctx_high.json` and `always_ctx_low.json`
    walls_file: Path | None = None  # `p2l/walls/prompt_size.json`; None means no big corpora
    runs_root: Path | None = None  # default: `<ladder_root>/runs`
    prefix: str = P2L_PREFIX
    ladder_ids: tuple[str, ...] = P2L_LADDER_IDS
    title: str = P2L_TITLE
    cutoff_s: float = DEFAULT_CUTOFF_S


def read_walls(path: Path) -> Walls:
    """The wall corpora from a `prompt-size` output file.

    Raises:
        ValueError: the file has no `H1000...` corpus, whose sheet count the figure's mark needs.
    """
    rows = [PromptSize.model_validate(r) for r in json.loads(path.read_text(encoding="utf-8"))]
    thousand = [r for r in rows if r.corpus_id.startswith("H1000")]
    if not thousand:
        found = [r.corpus_id for r in rows]
        raise ValueError(f"expected an H1000 corpus in {path}, found {found}")
    return Walls(tuple((r.corpus_id, r.prompt_chars) for r in rows), thousand[0].sheets)


def _policies(settings: LadderSettings) -> dict[str, CascadePolicy]:
    """The five arms' policies: the ContextRAG pair from files, the V2T tiers and cascade."""
    return {
        CTX_HIGH: load_policy(settings.ctx_policy_dir / "always_ctx_high.json"),
        CTX_LOW: load_policy(settings.ctx_policy_dir / "always_ctx_low.json"),
        CYP: load_policies(V2T_REFERENCES_DIR)["always_c_v2t"],
        AG: load_policies(V2T_REFERENCES_DIR)["always_g_v2t"],
        CASCADE: load_policies(V2T_POLICIES_DIR)[CASCADE_POLICY],
    }


def _corpus_inputs(settings: LadderSettings, corpus_id: str) -> CorpusInputs:
    runs_root = settings.runs_root or settings.ladder_root / "runs"
    prefix = settings.prefix
    candidates = {arm: runs_root / f"{prefix}-{i}-{corpus_id}" for arm, i in _RUN_INFIX.items()}
    return CorpusInputs(
        corpus_id=corpus_id,
        questions_root=settings.ladder_root / "questions",
        corpora_root=settings.ladder_root / "corpora",
        run_dirs={arm: path for arm, path in candidates.items() if path.is_dir()},
    )


def build_report(settings: LadderSettings) -> tuple[LadderReport, int]:
    """Score every rung and build the report; also returns the `H1000` sheet count for the mark."""
    walls = read_walls(settings.walls_file) if settings.walls_file else Walls((), NO_WALL_SHEETS)
    policies = _policies(settings)
    inputs = [_corpus_inputs(settings, i) for i in settings.ladder_ids]
    corpora = [score_corpus(i, policies, settings.cutoff_s) for i in inputs]
    wall_settings = WallSettings(big_prompts=walls.big_prompts)
    report = build_ladder_report(
        corpora, settings.cutoff_s, list(settings.ladder_ids), wall_settings, V2_EDITION
    )
    return report, walls.h1000_sheets


def _relabel_cascade(paths: list[Path]) -> None:
    """Name the cascade arm after its real policy in the written files."""
    for path in paths:
        text = path.read_text(encoding="utf-8").replace(CASCADE, CASCADE_POLICY)
        path.write_text(text, encoding="utf-8")


def write_p2l_report(settings: LadderSettings) -> tuple[LadderReport, list[Path]]:
    """Build and write `report.{md,json}`, `figure.csv` and `figure_marks.csv`.

    Returns the report read back from the relabelled `report.json`, so arm names match the files.
    """
    report, h1000_sheets = build_report(settings)
    paths = write_report(report, settings.out_dir, h1000_sheets, settings.title)
    _relabel_cascade(paths)
    written = paths[1].read_text(encoding="utf-8")  # report.json is the second path
    return LadderReport.model_validate_json(written), paths
