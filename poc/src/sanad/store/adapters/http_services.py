"""Reads the other services over HTTP, with short timeouts so the shop never hangs."""
import httpx

from ..domain.models import NO_ADVICE, Advice, Offer, ServiceState
from ..domain.ports import OfferReader, Recommender, ServiceMonitor

FAST = httpx.Timeout(1.5)


class CampaignServiceOffers(OfferReader):
    def __init__(self, url: str, store_key: str, transport: httpx.BaseTransport | None = None):
        self.http = httpx.Client(base_url=url, headers={"x-store-key": store_key}, timeout=FAST, transport=transport)

    def live(self) -> list[Offer]:
        try:
            answer = self.http.get("/campaigns/live").raise_for_status().json()
            return [Offer(o["segment"], o["discount"], o["message_ar"], o["message_en"], o["products"]) for o in answer]
        except (httpx.HTTPError, ValueError, KeyError):
            return []


class PersonalizationService(Recommender):
    def __init__(self, url: str, store_key: str, transport: httpx.BaseTransport | None = None):
        self.http = httpx.Client(base_url=url, headers={"x-store-key": store_key}, timeout=FAST, transport=transport)

    def advice(self, customer_id: str) -> Advice:
        try:
            return Advice(**self.http.get(f"/recommendations/{customer_id}").raise_for_status().json())
        except (httpx.HTTPError, ValueError, TypeError):
            return NO_ADVICE

    def record(self, customer_id: str, kind: str, sku: str) -> bool:
        try:
            return self.http.post("/events", json={"customer_id": customer_id, "kind": kind, "sku": sku}).is_success
        except httpx.HTTPError:
            return False

    def overview(self) -> dict | None:
        try:
            return self.http.get("/overview", timeout=10).raise_for_status().json()
        except (httpx.HTTPError, ValueError):
            return None


class HttpServiceMonitor(ServiceMonitor):
    """Asks each service one cheap question."""

    def __init__(self, questions: dict[str, tuple[str, dict]], transport: httpx.BaseTransport | None = None):
        self.questions, self.http = questions, httpx.Client(timeout=FAST, transport=transport)

    def check(self) -> list[ServiceState]:
        return [self._ask(name, url, headers) for name, (url, headers) in self.questions.items()]

    def _ask(self, name: str, url: str, headers: dict) -> ServiceState:
        try:
            answer = self.http.get(url, headers=headers).raise_for_status()
            detail = answer.json() if "json" in answer.headers.get("content-type", "") else None
            return ServiceState(name, True, detail if isinstance(detail, dict) else {"items": detail} if detail is not None else None)
        except (httpx.HTTPError, ValueError):
            return ServiceState(name, False)
