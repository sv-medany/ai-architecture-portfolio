from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    category: str
    picture: str
    price: float
    stock: int


@dataclass(frozen=True)
class Offer:
    segment: str
    discount: int
    message_ar: str
    message_en: str
    products: list[str]


@dataclass(frozen=True)
class PricedItem:
    item: Item
    price: float
    discount: int


@dataclass(frozen=True)
class Advice:
    """What the recommendation service says about one customer."""
    segment: str | None
    rung: str
    reason: str
    skus: list[str]


NO_ADVICE = Advice(None, "none", "Recommendations are not available, so this is the normal order", [])


@dataclass(frozen=True)
class Home:
    """What one customer sees."""
    greeting: str
    advice: Advice
    offers: list[Offer]
    items: list[PricedItem]


@dataclass(frozen=True)
class ServiceState:
    name: str
    is_up: bool
    detail: dict | None = None
