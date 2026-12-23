import json

import httpx
import pytest

from sanad.shared.config import Settings
from sanad.shared.llm.factory import model_factory
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.ollama import OllamaChat, OllamaClient, OllamaEmbedder
from sanad.shared.llm.models import Message, Role, ToolCall
from sanad.shared.llm.ports import ModelUnavailable


class Host:
    def __init__(self, name, works):
        self.name, self.works, self.calls, self.last = name, works, 0, ""

    def complete(self, system, user, schema=None):
        self.calls, self.last = self.calls + 1, user
        if not self.works:
            raise ModelUnavailable
        return "ok"


def ollama(reply):
    return OllamaClient("http://test", transport=httpx.MockTransport(reply))


def test_failover_and_circuit_breaker():
    first, second, now = Host("first", False), Host("second", True), [0.0]
    gateway = LLMGateway([first, second], clock=lambda: now[0])
    assert [gateway.complete("s", "call 0551234567").host for _ in range(5)] == ["second"] * 5
    assert first.calls == 3                       # after three failures it is left alone
    assert "0551234567" not in second.last        # masked again before leaving
    now[0], first.works = 61, True
    assert gateway.complete("s", "u").host == "first"


def test_every_host_down():
    with pytest.raises(ModelUnavailable):
        LLMGateway([Host("only", False)]).complete("s", "u")


def test_ollama_chat_and_embeddings():
    def reply(request):
        body = json.loads(request.content)
        if request.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[1.0, 0.0]] * len(body["input"])})
        assert body["think"] is False and body["stream"] is False
        return httpx.Response(200, json={"message": {"content": " hello "}})
    assert OllamaChat(ollama(reply), "m").complete("s", "u") == "hello"
    assert OllamaEmbedder(ollama(reply), "e").embed_documents(["a", "b"]) == [[1.0, 0.0]] * 2


def test_ollama_tool_calls():
    message = {"content": "", "tool_calls": [{"function": {"name": "find_products", "arguments": {"words": "coffee"}}}]}
    turn = OllamaChat(ollama(lambda _: httpx.Response(200, json={"message": message})), "m").next_turn([Message(Role.USER, "hi")], [])
    assert turn.calls == [ToolCall("find_products", {"words": "coffee"})]


@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(200, text="not json"), httpx.Response(200, json={})])
def test_bad_replies_become_model_unavailable(response):
    chat = OllamaChat(ollama(lambda _: response), "m")
    with pytest.raises(ModelUnavailable):
        chat.complete("s", "u")
    with pytest.raises(ModelUnavailable):
        chat.next_turn([], [])


def test_factory_builds_each_mode():
    assert model_factory(Settings(mode="offline")).chat_hosts() == []
    hosts = model_factory(Settings(mode="ollama", fallback_url="http://second")).chat_hosts()
    assert len(hosts) == 2 and hosts[0].model == hosts[1].model


def test_factory_rejects_an_unknown_mode():
    with pytest.raises(ValueError):
        model_factory(Settings(mode="cloud"))
