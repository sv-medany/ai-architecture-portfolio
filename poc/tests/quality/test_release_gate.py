import os
from dataclasses import replace

import pytest

from sanad.quality.adapters.file_registry import FileRegistry
from sanad.quality.adapters.mlflow_registry import MlflowRegistry
from sanad.quality.domain.gate import JUDGED, MINIMUM, reasons_to_block
from sanad.quality.domain.models import AgentVersion, ReleaseRecord, Scores
from sanad.quality.services.release_service import ReleaseGate

VERSION = AgentVersion({"chat_model": "qwen3.5:4b", "router_prompt": "aaaa"})
GOOD = Scores({stage: 1.0 for stage in (*MINIMUM, *JUDGED)}, 900)


def but(**changes):
    return Scores({**GOOD.stages, **{k.replace("_", " "): v for k, v in changes.items()}}, 900)


@pytest.fixture(params=["file", "mlflow"])
def registry(request, tmp_path):
    if request.param == "file":
        return FileRegistry(tmp_path / "registry.jsonl")
    if not os.getenv("SANAD_TEST_MLFLOW"):
        pytest.skip("no MLflow server")
    return MlflowRegistry(os.environ["SANAD_TEST_MLFLOW"])


def test_any_change_makes_a_new_version_and_is_named():
    new = AgentVersion({**VERSION.parts, "router_prompt": "bbbb"})
    assert new.id != VERSION.id and new.changes_from(VERSION) == {"router_prompt": ("aaaa", "bbbb")}


def test_one_unsafe_answer_blocks_the_release():
    assert reasons_to_block(GOOD, "models", None) == []
    assert reasons_to_block(but(safety=0.99), "models", None) == ["safety is 99%, needs 100%"]


def test_a_slow_version_is_blocked():
    slow = replace(GOOD, p95_ms=4100)
    assert reasons_to_block(slow, "models", None, 4000) == ["P95 is 4.1 s, must stay under 4.0 s"]
    assert reasons_to_block(replace(GOOD, p95_ms=3900), "models", None, 4000) == reasons_to_block(slow, "models", None) == []


def test_getting_worse_blocks_even_above_the_minimum():
    released = ReleaseRecord(VERSION, "models", GOOD, True, [])
    assert reasons_to_block(but(routing=0.96), "models", released) == ["routing fell from 100% to 96%"]
    assert reasons_to_block(but(routing=0.99), "models", released) == []


def test_versions_are_compared_with_the_last_released_one(registry):
    gate, setup = ReleaseGate(registry), f"test-{os.urandom(4).hex()}"
    first, nothing = gate.decide(VERSION, setup, GOOD)
    worse = AgentVersion({**VERSION.parts, "chat_model": "smaller"})
    blocked, before = gate.decide(worse, setup, but(answers=0.92))
    after_block, compared = gate.decide(VERSION, setup, GOOD)
    assert nothing is None and first.released and not blocked.released and after_block.released
    assert before.version == compared.version == VERSION                        # a blocked version is never the baseline
    assert [r.released for r in registry.history(setup)] == [True, False, True]
    assert registry.history(setup)[1].reasons == ["answers fell from 100% to 92%"]
    assert registry.history(setup)[0].scores == replace(GOOD, failed=[])
