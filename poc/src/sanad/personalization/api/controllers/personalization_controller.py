from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException

from ...bootstrap import CATALOGUE, PersonalizationServices
from ...domain.models import Event, Kind
from ..schemas import EventForm, OverviewView, RecommendationsView

PRODUCTS = {sku: (category, price) for sku, category, price in CATALOGUE}


class PersonalizationController:
    def __init__(self, services: PersonalizationServices, collect_now: bool):
        self.services, self.collect_now = services, collect_now

    def record(self, form: EventForm) -> None:
        if form.sku not in PRODUCTS:
            raise HTTPException(422, "Unknown product")
        category, price = PRODUCTS[form.sku]                               # never trust a price from the browser
        self.services.stream.publish([Event(uuid4().hex, form.customer_id, form.kind, form.sku, category, price if form.kind == Kind.PURCHASE else 0, datetime.now(UTC))])
        if self.collect_now:
            self.services.collect.run_once()

    def recommend(self, customer_id: str) -> RecommendationsView:
        return RecommendationsView.model_validate(self.services.recommend.for_customer(customer_id))

    def overview(self) -> OverviewView:
        return OverviewView.model_validate(self.services.overview.now())
