from .models import Item, Offer, PricedItem

EVERYONE = "all"


def offers_for(segment: str | None, offers: list[Offer]) -> list[Offer]:
    return [offer for offer in offers if offer.segment in (EVERYONE, segment)]


def price(item: Item, offers: list[Offer]) -> PricedItem:
    """The best single discount wins. Discounts are never added together."""
    discount = max((offer.discount for offer in offers if item.sku in offer.products), default=0)
    return PricedItem(item, round(item.price * (1 - discount / 100), 2), discount)
