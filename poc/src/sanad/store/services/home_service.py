from ..domain.models import Home
from ..domain.ports import CustomerRepository, ItemRepository, OfferReader, Recommender
from ..domain.pricing import offers_for, price


class HomeService:
    def __init__(self, items: ItemRepository, customers: CustomerRepository, offers: OfferReader, recommender: Recommender):
        self.items, self.customers, self.offers, self.recommender = items, customers, offers, recommender

    def home(self, customer_id: str) -> Home:
        advice = self.recommender.advice(customer_id)
        offers = offers_for(advice.segment, self.offers.live())
        place = {sku: n for n, sku in enumerate(advice.skus)}
        items = sorted(self.items.all(), key=lambda item: place.get(item.sku, len(place)))
        return Home(self.customers.name(customer_id) or "Guest", advice, offers, [price(item, offers) for item in items])

    def record(self, customer_id: str, kind: str, sku: str) -> bool:
        return self.recommender.record(customer_id, kind, sku)

    def customers_overview(self) -> dict | None:
        return self.recommender.overview()
