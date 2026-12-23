import pytest
from fastapi.testclient import TestClient

from sanad.assistant.api.app import create_app
from sanad.shared.config import Settings


@pytest.fixture()
def client():
    return TestClient(create_app(Settings(mode="offline")))


def ask(client, message, token=None):
    token = token or client.get("/demo-token/customer/c1").json()["token"]
    return client.post("/chat", json={"message": message}, headers={"x-token": token})


def test_chat_returns_an_answer_and_its_trace(client):
    reply = ask(client, "Where is order 1043?").json()
    assert "on the way" in reply["answer"] and reply["trace"]["roads"] == ["order"]


def test_bad_token(client):
    assert ask(client, "hi", "c1.fake").status_code == 401


def test_rate_limit(client):
    assert [ask(client, "hi").status_code for _ in range(21)][-2:] == [200, 429]


def test_page_loads(client):
    assert "Sanad" in client.get("/").text
