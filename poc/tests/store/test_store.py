import httpx
import pytest
from fastapi.testclient import TestClient

from sanad.shared.config import Settings
from sanad.store.adapters.demo_repositories import DemoCustomers, DemoItems
from sanad.store.adapters.http_services import CampaignServiceOffers, PersonalizationService
from sanad.store.api.app import create_app
from sanad.store.domain.models import Item, Offer
from sanad.store.domain.pricing import offers_for, price
from sanad.store.services.home_service import HomeService

HEADPHONES = Item("AUD-101", "Headphones", "electronics", "", 200, 240)


def offer(segment, discount, *products):
    return Offer(segment, discount, "ar", "en", list(products) or ["AUD-101"])


def test_customers_only_get_offers_for_their_segment():
    offers = [offer("loyal", 10), offer("all", 5)]
    assert [o.discount for o in offers_for("loyal", offers)] == [10, 5]
    assert [o.discount for o in offers_for("new", offers)] == [o.discount for o in offers_for(None, offers)] == [5]


def test_discounts_are_never_added_together():
    assert price(HEADPHONES, [offer("all", 10), offer("loyal", 20)]).price == 160
    assert price(HEADPHONES, [offer("all", 50, "COF-201")]).price == 200


@pytest.mark.parametrize("answer", [httpx.Response(500), httpx.Response(200, text="oops"), httpx.Response(200, json=[{"bad": 1}])])
def test_the_shop_keeps_working_when_campaigns_are_down(answer):
    offers = CampaignServiceOffers("http://campaigns", "key", httpx.MockTransport(lambda _: answer))
    recommender = PersonalizationService("http://personalization", "key", httpx.MockTransport(lambda _: answer))
    home = HomeService(DemoItems(), DemoCustomers(), offers, recommender).home("c1")
    assert home.greeting == "Sara" and home.offers == [] and all(i.discount == 0 for i in home.items)
    assert home.advice.rung == "none" and len(home.items) == len(DemoItems().all())


def test_pages_load():
    client = TestClient(create_app(Settings(mode="offline", campaigns_url="http://127.0.0.1:9", personalization_url="http://127.0.0.1:9", assistant_url="http://127.0.0.1:9")))
    assert "Sanad store" in client.get("/").text and "doing now" in client.get("/system.html").text
    assert {s["is_up"] for s in client.get("/api/system").json()} == {False}
    assert client.get("/api/home?customer=nobody").json()["greeting"] == "Guest"


def test_recommended_products_come_first():
    advice = {"segment": "loyal", "rung": "personal", "reason": "", "skus": ["TEA-204", "BAL-401"]}
    recommender = PersonalizationService("http://p", "key", httpx.MockTransport(lambda _: httpx.Response(200, json=advice)))
    offers = CampaignServiceOffers("http://c", "key", httpx.MockTransport(lambda _: httpx.Response(200, json=[{"segment": "loyal", "discount": 10, "message_ar": "", "message_en": "", "products": ["BAL-401"]}])))
    items = HomeService(DemoItems(), DemoCustomers(), offers, recommender).home("c1").items
    assert [i.item.sku for i in items[:2]] == ["TEA-204", "BAL-401"] and items[1].discount == 10
