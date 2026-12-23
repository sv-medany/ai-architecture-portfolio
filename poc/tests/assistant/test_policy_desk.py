"""Only the policy team can publish, and what they publish goes through the same checks."""
import shutil

import pytest
from fastapi.testclient import TestClient

from sanad.assistant.api.app import create_app
from sanad.assistant.api.dependencies import COOKIE
from sanad.shared.config import Settings
from sanad.shared.security.tokens import Identity, make_token

HEADER = "doc_id: returns-en\nversion: {}\nlanguage: en\neffective_from: 2026-12-23\neffective_to:\n---\n"
RULES = "1. Delivery damage\nBroken items can be returned within 30 days.\n2. Electronics\nHeadphones can be returned within 10 days.\n3. Chargers\nCharger SKU-4471 can be returned within 7 days.\n"


@pytest.fixture()
def client(tmp_path):
    source = Settings().policies
    shutil.copytree(source, tmp_path / "policies")
    shutil.copy(source.parent / "index_checks.json", tmp_path)
    return TestClient(create_app(Settings(mode="offline", policies=tmp_path / "policies")))


def sign_in(client, name="mona", password=Settings().demo_password):
    return client.post("/desk/login", json={"username": name, "password": password}).status_code


def test_only_the_policy_team_gets_in(client):
    upload = {"text": HEADER.format(3) + RULES}
    assert client.post("/desk/policies", json=upload).status_code == client.get("/desk/policies").status_code == 401
    client.cookies.set(COOKIE, make_token(Identity("customer", "e1"), client.app.state.settings.secret), path="/desk")
    assert client.post("/desk/policies", json=upload).status_code == 401
    client.cookies.clear()
    assert sign_in(client, password="guess") == sign_in(client, "nobody") == 401


def test_a_published_document_is_recorded_and_never_overwritten(client):
    assert sign_in(client) == 200
    assert client.post("/desk/policies", json={"text": HEADER.format(3) + RULES}).json() == {"document": "returns-en-v3"}
    desk = client.get("/desk/policies").json()
    assert "returns-en-v3" in desk["documents"] and (desk["changes"][0]["editor"], desk["changes"][0]["action"]) == ("Mona", "published")
    again = client.post("/desk/policies", json={"text": HEADER.format(3) + "1. Other\nText"})
    assert again.status_code == 422 and "higher version" in again.json()["detail"]
    assert client.delete("/desk/policies/returns-en-v3").status_code == 202
    assert client.delete("/desk/policies/returns-en-v3").status_code == 404


@pytest.mark.parametrize("text", ["just text", HEADER.format(3).replace("returns-en", "../secrets") + RULES, HEADER.format("two") + RULES])
def test_an_unreadable_document_is_refused_at_the_door(client, text):
    sign_in(client)
    assert client.post("/desk/policies", json={"text": text}).status_code == 422


def test_the_desk_page_loads(client):
    assert "policy desk" in client.get("/desk").text and client.get("/desk.js").status_code == 200
