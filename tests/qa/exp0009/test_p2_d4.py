"""P2 D4 copy: cache-only without the flag (zero requests), and a paid run writes `d4.json`."""

from __future__ import annotations

from pathlib import Path

import pytest
from p2_fixtures import REPO, fresh_built

from plantgraph.exp0004 import storage
from plantgraph.exp0004.d4_session import DEFAULT_PIN_PATH, LlmOptions
from plantgraph.exp0004.deciders import DeciderRun
from plantgraph.llm.fake_transport import FakeTransport, ScriptedReply
from plantgraph.llm.models import CacheMiss
from plantgraph.qa.exp0009 import identity_commands

SAME = '{"same_item": true, "reason": "same pump, spelled twice"}'


def _options(tmp_path: Path, transport: FakeTransport, **flags: object) -> LlmOptions:
    return LlmOptions(
        pin_path=REPO / DEFAULT_PIN_PATH,
        cache_path=tmp_path / "cache_d4.sqlite",
        http_client=transport.as_httpx_client(),
        **flags,  # type: ignore[arg-type]
    )


def test_p2_d4_without_the_flag_and_an_empty_cache_makes_no_request(tmp_path: Path) -> None:
    directory = fresh_built(tmp_path)
    transport = FakeTransport(default_reply=ScriptedReply(text=SAME, cost_usd=0.0001))
    with pytest.raises(CacheMiss):
        identity_commands.decide_d4(directory, _options(tmp_path, transport))
    assert len(transport.requests) == 0
    assert not storage.decision_path(directory, "d4").exists()


def test_p2_d4_paid_run_asks_once_per_candidate_and_writes_the_decision(tmp_path: Path) -> None:
    directory = fresh_built(tmp_path)
    transport = FakeTransport(default_reply=ScriptedReply(text=SAME, cost_usd=0.0001))
    options = _options(tmp_path, transport, allow_paid_calls=True, max_spend_usd=1.0)
    run = identity_commands.decide_d4(directory, options)
    stored = storage.read_model(storage.decision_path(directory, "d4"), DeciderRun)
    assert stored == run
    assert run.llm is not None and run.llm.n_calls == len(transport.requests) == len(run.said_same)
    assert (directory / "decisions" / "d4_calls.json").is_file()
    assert (directory / "decisions" / "d4_llm_calls.jsonl").is_file()
