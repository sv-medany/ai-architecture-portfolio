"""What the API accepts and returns."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ItemView(FromDomain):
    sku: str
    name: str
    category: str
    picture: str
    price: float
    stock: int


class PricedItemView(FromDomain):
    item: ItemView
    price: float
    discount: int


class OfferView(FromDomain):
    segment: str
    discount: int
    message_ar: str
    message_en: str
    products: list[str]


class AdviceView(FromDomain):
    segment: str | None
    rung: str
    reason: str


class HomeView(FromDomain):
    greeting: str
    advice: AdviceView
    offers: list[OfferView]
    items: list[PricedItemView]


class ServiceStateView(FromDomain):
    name: str
    is_up: bool
    detail: dict | None


class EventForm(BaseModel):
    customer: str = Field(min_length=1, max_length=64)
    kind: Literal["view", "cart", "purchase"]
    sku: str = Field(max_length=20)


class PageSettings(BaseModel):
    assistant_page: str
    portal_page: str
