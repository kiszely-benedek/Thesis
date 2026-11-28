"""The identity arm's end-to-end report: EXP-0004's `e2e_report`, plain arm's paths as parameters.

The report compares V (a plant whose cross-sheet tags were re-written) answered through three
resolvers (d0, d2, d4: the three ways of deciding that two tags name the same equipment) against a
**plain** arm: the same plant without re-written tags. The frozen `exp0004.e2e_report` looks for
the plain arm under `runs/S7-*` (EXP-0007's run prefix). P2's plain runs are P1c's `S9-*`, so this
module is that script with the prefix and the three folders as parameters. Everything else (the
join, the scoring, the claims E1-E4) is the frozen code, called as it calls it. The plain column
keeps the label `R5` that the frozen tables use.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from plantgraph.exp0004.e2e_report_load import ArmInput, headline_ids, load_arm
from plantgraph.exp0004.e2e_report_models import R5_ARM, RESOLVER_ARMS, ArmData, E2EReport, v_arm
from plantgraph.exp0004.e2e_report_render import render_markdown
from plantgraph.exp0004.e2e_report_tables import PlantArms, build_pooled_e2e_report
from plantgraph.qa.cascade.limits import SETTINGS
from plantgraph.qa.cascade.policy import load_policy

POLICY_PATH = Path("src/plantgraph/qa/cascade/policies_v2t/cascade_v4_iso.json")
SETTING = "A"  # setting A of the V2T-A freeze: a 120 s cutoff
TITLE = "# EXP-0009 P2 end-to-end identity report (v2.2 plants)"
LABEL_NOTE = (
    "The column labelled `R5` is the plain arm: the same plant without re-written tags "
    "(P1c's `S9-*` runs), read in place."
)


@dataclass(frozen=True)
class PlainSource:
    """Where the plain arm's runs, question files and corpus records live, and the run prefix."""

    runs_root: Path
    questions_root: Path
    corpora_root: Path
    prefix: str

    def arm_input(self, plant_id: str) -> ArmInput:
        """The plain arm of one plant."""
        return ArmInput(
            label=R5_ARM,
            corpus_id=plant_id,
            cypher_run=self.runs_root / f"{self.prefix}-CYP-{plant_id}",
            agent_run=self.runs_root / f"{self.prefix}-AG-{plant_id}",
            questions_root=self.questions_root,
            corpora_root=self.corpora_root,
        )


def p1c_plain(root: Path) -> PlainSource:
    """P1c's plain runs (`p1c/runs/S9-*`) under the EXP-0009 folder `root`."""
    return PlainSource(root / "p1c" / "runs", root / "questions", root / "corpora", "S9")


def exp0008_plain(r5_root: Path, prefix: str = "S7") -> PlainSource:
    """EXP-0008's plain runs as `exp0004.e2e_report` reads them (`<r5_root>/runs/S7-*`)."""
    return PlainSource(r5_root / "runs", r5_root / "questions", r5_root / "corpora", prefix)


def v_input(e2e_root: Path, v_corpus: str, resolver: str) -> ArmInput:
    """The V arm of one plant under one resolver (a public copy of `e2e_report._v_input`)."""
    arm_root = e2e_root / resolver
    return ArmInput(
        label=v_arm(resolver),
        corpus_id=v_corpus,
        cypher_run=arm_root / "live" / "runs" / f"E2E-CYP-{v_corpus}-{resolver}",
        agent_run=arm_root / "live" / "runs" / f"E2E-AG-{v_corpus}-{resolver}",
        questions_root=arm_root / "questions",
        corpora_root=arm_root / "live" / "corpora",
    )


def _load_plant(
    plain: PlainSource, e2e_root: Path, headline_root: Path, plain_id: str, v_id: str, n: int
) -> PlantArms:
    """The four arms of one plant; V arms are scored on the plain arm's headline ids."""
    policy = load_policy(POLICY_PATH)
    cutoff_s = SETTINGS[SETTING].cutoff_s
    questions, ids = headline_ids(headline_root, plain_id, n)
    inputs = [plain.arm_input(plain_id), *(v_input(e2e_root, v_id, r) for r in RESOLVER_ARMS)]
    arms: dict[str, ArmData] = {}
    for arm_input in inputs:
        print(f"loading {arm_input.corpus_id} {arm_input.label} ...", flush=True)  # slow graphs
        arms[arm_input.label] = load_arm(arm_input, policy, cutoff_s, ids, n)
    return PlantArms(plain_id, arms, questions)


def build_identity_report(
    plain: PlainSource,
    e2e_root: Path,
    headline_root: Path,
    plants: Sequence[tuple[str, str]],
    headline_n: int,
) -> E2EReport:
    """The pooled E1-E4 report over `plants`, each a (plain corpus id, V corpus id) pair.

    Args:
        plain: where the plain arm lives.
        e2e_root: the folder holding `d0/`, `d2/` and `d4/` (each with `live/` and `questions/`).
        headline_root: the question folder whose `splits.json` defines the scored scope.
        plants: (plain corpus id, V corpus id) per plant.
        headline_n: scored questions per plant that every arm must hold.
    """
    loaded = [_load_plant(plain, e2e_root, headline_root, p, v, headline_n) for p, v in plants]
    return build_pooled_e2e_report(
        loaded, load_policy(POLICY_PATH).name, SETTINGS[SETTING].cutoff_s
    )


def render_identity_markdown(report: E2EReport) -> str:
    """The frozen Markdown with this stage's title and the note on the `R5` label."""
    _, _, body = render_markdown(report).partition("\n")
    return f"{TITLE}\n\n{LABEL_NOTE}\n{body}"


def write_identity_report(report: E2EReport, out: Path) -> None:
    """Write `report.md` and `report.json` into `out`."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(render_identity_markdown(report), encoding="utf-8")
    (out / "report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
