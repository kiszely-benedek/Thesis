"""EXP-0004's `build`, `rebuild`, `decide` and `decide_d4`, run on a v2.2 corpus (`CorpusV22`).

The frozen originals call `Corpus` directly (a v2.1 plant), so each is copied here with that one
call swapped. Each copy names its original. Everything they hand to EXP-0004 (pair labels,
scoring, the D4 session) is EXP-0004's own code. A decision file is never overwritten.
"""

from __future__ import annotations

from pathlib import Path

from plantgraph.exp0004 import storage
from plantgraph.exp0004.d4_commands import PairCalls
from plantgraph.exp0004.d4_prompt import prompt_sha256
from plantgraph.exp0004.d4_session import LlmOptions, open_decider
from plantgraph.exp0004.d4_stats import summarize
from plantgraph.exp0004.deciders import DeciderRun, make_decider, run_decider
from plantgraph.exp0004.description import describe
from plantgraph.exp0004.pairs import PairFile, build_pair_records
from plantgraph.exp0004.tuning import Taus
from plantgraph.qa.exp0009.identity_corpus import CorpusFileV22, CorpusSpecV22, CorpusV22

FREE_DECIDERS = ("d0", "d1", "d2")  # the deciders that need no model


def build(spec: CorpusSpecV22, directory: Path) -> CorpusFileV22:
    """Copy of `exp0004.commands.build`: write `corpus.json` and `pairs.json` for a v2.2 corpus."""
    if storage.corpus_path(directory).exists():
        raise FileExistsError(
            f"expected no corpus in {directory} (a measurement is never overwritten)"
        )
    corpus = CorpusV22(spec)
    records = build_pair_records(corpus)
    corpus_file = CorpusFileV22(spec=spec, description=describe(corpus, records))
    storage.write_model(storage.corpus_path(directory), corpus_file)
    storage.write_model(
        storage.pairs_path(directory), PairFile(corpus_id=spec.corpus_id, pairs=records)
    )
    return corpus_file


def rebuild(directory: Path) -> CorpusV22:
    """Copy of `exp0004.commands.rebuild`: rebuild the corpus and check it is the labelled one.

    Raises:
        ValueError: the rebuilt candidate pairs differ from `pairs.json`.
    """
    spec = storage.read_model(storage.corpus_path(directory), CorpusFileV22).spec
    corpus = CorpusV22(spec)
    stored = storage.read_model(storage.pairs_path(directory), PairFile).pairs
    if build_pair_records(corpus) != stored:
        raise ValueError(
            f"expected the rebuilt corpus to match {storage.pairs_path(directory)}, "
            "found a difference"
        )
    return corpus


def decide_free(directory: Path, taus_json: Path) -> dict[str, DeciderRun]:
    """Run d0, d1 and d2 on ONE rebuild and write their decision files.

    The frozen `decide` rebuilds the 1,000-sheet corpus once per decider; this does it once.

    Raises:
        FileExistsError: a decision file of d0, d1 or d2 exists (checked before the rebuild).
    """
    taus = storage.read_model(taus_json, Taus)  # a bad file fails before the slow rebuild
    existing = [d for d in FREE_DECIDERS if storage.decision_path(directory, d).exists()]
    if existing:
        raise FileExistsError(
            f"expected no decision file for {existing} in {directory} "
            "(a measurement is never overwritten), found them"
        )
    corpus = rebuild(directory)
    runs: dict[str, DeciderRun] = {}
    for decider_id in FREE_DECIDERS:
        run = run_decider(corpus, make_decider(decider_id, _tau_of(decider_id, taus)))
        storage.write_model(storage.decision_path(directory, decider_id), run)
        runs[decider_id] = run
    return runs


def _tau_of(decider_id: str, taus: Taus) -> float | None:
    """d0 takes no threshold; d1 and d2 take the dev-tuned tau1 and tau2."""
    return {"d0": None, "d1": taus.tau1, "d2": taus.tau2}[decider_id]


def decide_d4(directory: Path, options: LlmOptions) -> DeciderRun:
    """Copy of `exp0004.d4_commands.decide_d4`: D4 on every candidate pair of a v2.2 corpus."""
    corpus = rebuild(directory)
    log_path = directory / "decisions" / "d4_llm_calls.jsonl"
    run_id = f"exp0004-d4-{corpus.spec.corpus_id}"
    with open_decider(options, log_path, run_id) as (decider, pin):
        run = run_decider(corpus, decider)
        stats = summarize(decider.calls, pin.pin_hash(), prompt_sha256())
    run = run.model_copy(update={"llm": stats})
    storage.write_model(storage.decision_path(directory, "d4"), run)
    storage.write_model(directory / "decisions" / "d4_calls.json", PairCalls(calls=decider.calls))
    return run
