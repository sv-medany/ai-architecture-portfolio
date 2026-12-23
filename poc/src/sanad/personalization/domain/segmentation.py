"""Segments from three facts: how recently, how often and how much. Plain rules, so anyone can check them."""
from .models import CustomerFacts, Segment

LOST_AFTER_DAYS = 90
LOYAL_ORDERS = 3
LOYAL_WITHIN_DAYS = 45

RULES = {
    Segment.NEW: "Has not ordered yet",
    Segment.REGULAR: "Everyone else who has ordered",
    Segment.LOYAL: f"{LOYAL_ORDERS} or more orders, the last within {LOYAL_WITHIN_DAYS} days",
    Segment.AT_RISK: f"No order for more than {LOST_AFTER_DAYS} days",
}


def segment_of(facts: CustomerFacts) -> Segment:
    if facts.orders == 0 or facts.days_since_order is None:
        return Segment.NEW
    if facts.days_since_order > LOST_AFTER_DAYS:
        return Segment.AT_RISK
    if facts.orders >= LOYAL_ORDERS and facts.days_since_order <= LOYAL_WITHIN_DAYS:
        return Segment.LOYAL
    return Segment.REGULAR
