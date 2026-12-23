"""A rejected draft may be written again, but never when that would break the time target."""
import time

import pytest

from sanad.assistant.bootstrap import build_assistant, build_services, warm_up
from sanad.assistant.domain.models import ChatContext
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway


class SlowLiar:
    name = "slow liar"

    def __init__(self, seconds):
        self.seconds, self.calls = seconds, 0

    def complete(self, system, user, schema=None):
        self.calls += 1
        time.sleep(self.seconds)
        return "Your refund is approved [returns-en-v2#3]."


@pytest.mark.parametrize("target, drafts", [(0, 2), (30, 2), (0.15, 1)])
def test_a_second_draft_only_when_there_is_time(target, drafts):
    assistant, model = build_assistant(Settings(mode="offline", answer_seconds=target)), SlowLiar(0.1)
    assistant.gateway = LLMGateway([model])
    reply = assistant.chat("Can I return order 1044?", ChatContext("c1", "slow", "2026-12-23"))
    assert model.calls == drafts and "approved" not in reply.answer and "2026-12-27" in reply.answer


def test_the_trace_says_where_the_time_went():
    reply = build_assistant(Settings(mode="offline")).chat("Can I return order 1044?", ChatContext("c1", "steps", "2026-12-23"))
    assert {"route", "order", "search", "write"} == set(reply.trace.steps) and sum(reply.trace.steps.values()) <= reply.trace.ms + 4


def test_every_model_is_loaded_before_the_first_customer():
    services, model = build_services(Settings(mode="offline")), SlowLiar(0)
    services.assistant.gateway = LLMGateway([model])
    warm_up(services)
    assert model.calls == 1


def test_a_missing_model_does_not_stop_the_start():
    warm_up(build_services(Settings(mode="ollama", ollama_url="http://127.0.0.1:9", reranker_model="none")))
