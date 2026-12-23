import pytest
from fastapi.testclient import TestClient

from sanad.campaigns.api.app import create_app
from sanad.campaigns.api.dependencies import COOKIE
from sanad.shared.config import Settings
from sanad.shared.security.tokens import Identity, make_token

SETTINGS = Settings(mode="offline")
SMALL = "Promote headphones to loyal customers with 10% off"
SHOP = {"x-store-key": SETTINGS.store_key}


@pytest.fixture()
def app():
    return create_app(SETTINGS)


def sign_in(app, username, password=SETTINGS.demo_password):
    client = TestClient(app)
    client.answer = client.post("/login", json={"username": username, "password": password})
    return client


def build(client, message=SMALL):
    url = f"/campaigns/{client.post('/campaigns').json()['id']}"
    return url, client.post(f"{url}/messages", json={"message": message}).json()


def live(app):
    return TestClient(app).get("/campaigns/live", headers=SHOP).json()


def test_a_small_campaign_goes_live_after_one_approval(app):
    noura = sign_in(app, "noura")
    url, reply = build(noura)
    assert reply["campaign"]["draft"]["status"] == "draft" and live(app) == []
    assert noura.post(f"{url}/approval", json={"version": 1}).json()["live_version"] == 1
    assert live(app)[0]["products"] == ["AUD-101", "AUD-102"]


def test_a_big_audience_also_needs_the_lead(app):
    noura, layla = sign_in(app, "noura"), sign_in(app, "layla")
    url, _ = build(noura, "Promote headphones to all customers with 10% off")
    assert layla.get(url).status_code == 404                                   # nothing to review yet
    assert noura.post(f"{url}/approval", json={"version": 1}).json()["draft"]["status"] == "waiting_for_lead"
    assert live(app) == [] and noura.post(f"{url}/lead-approval", json={"version": 1}).status_code == 403
    assert layla.get("/campaigns").json()[0]["manager"] == "Noura"
    assert layla.post(f"{url}/lead-approval", json={"version": 1}).json()["live_version"] == 1


def test_an_edit_keeps_the_approved_version_live(app):
    noura = sign_in(app, "noura")
    url, _ = build(noura)
    noura.post(f"{url}/approval", json={"version": 1})
    edited = noura.post(f"{url}/messages", json={"message": "leave out AUD-102"}).json()["campaign"]
    assert (edited["draft"]["version"], edited["draft"]["status"], edited["live_version"]) == (2, "draft", 1)
    assert noura.post(f"{url}/approval", json={"version": 1}).status_code == 409
    assert live(app)[0]["products"] == ["AUD-101", "AUD-102"]
    noura.post(f"{url}/approval", json={"version": 2})
    assert live(app)[0]["products"] == ["AUD-101"]
    noura.post(f"{url}/stop")
    assert live(app) == []


@pytest.mark.parametrize("name,password", [("noura", "wrong"), ("nobody", SETTINGS.demo_password), ("omar", SETTINGS.demo_password)])
def test_sign_in_gives_nothing_away(app, name, password):
    answer = sign_in(app, name, password).answer
    assert (answer.status_code, answer.json()["detail"]) == (401, "Wrong name or password")


def test_password_guessing_is_slowed(app):
    assert [sign_in(app, "noura", "guess").answer.status_code for _ in range(6)][-1] == 429


def test_only_staff_get_in(app):
    stranger = TestClient(app)
    assert stranger.get("/campaigns").status_code == stranger.post("/campaigns").status_code == 401
    stranger.cookies.set(COOKIE, make_token(Identity("customer", "c1"), SETTINGS.secret))
    assert stranger.get("/campaigns").status_code == 401                       # a customer's token is not a staff account
    stranger.cookies.set(COOKIE, make_token(Identity("category_manager", "m3"), SETTINGS.secret))
    assert stranger.get("/campaigns").status_code == 401                       # Omar left the company


def test_managers_never_see_each_others_campaigns(app):
    noura, faisal = sign_in(app, "noura"), sign_in(app, "faisal")
    url, _ = build(noura)
    assert faisal.get(url).status_code == faisal.post(f"{url}/approval", json={"version": 1}).status_code == 404
    assert faisal.get("/campaigns").json() == []


def test_live_offers_are_for_the_shop_only(app):
    assert TestClient(app).get("/campaigns/live").status_code == sign_in(app, "noura").get("/campaigns/live").status_code == 403
