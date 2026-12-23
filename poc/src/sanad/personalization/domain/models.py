from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class Kind(StrEnum):
    VIEW = "view"
    CART = "cart"
    PURCHASE = "purchase"


class Segment(StrEnum):
    NEW = "new"
    REGULAR = "regular"
    LOYAL = "loyal"
    AT_RISK = "at risk"


class Rung(StrEnum):
    """How much we know about a customer decides what we may show."""
    POPULAR = "popular"
    SEGMENT = "segment"
    PERSONAL = "personal"


@dataclass(frozen=True)
class Event:
    id: str                          # Kafka may deliver twice; the ID lets us count once
    customer_id: str
    kind: Kind
    sku: str
    category: str
    amount: float
    at: datetime


@dataclass(frozen=True)
class CustomerFacts:
    """What the Customer Store knows, summed per customer."""
    customer_id: str
    events: int
    orders: int
    spend: float
    days_since_order: int | None
    days_since_first: int
    by_category: dict[str, int]


@dataclass(frozen=True)
class Profile:
    """Everything the online path may use about one customer. Stored in Redis."""
    customer_id: str
    segment: Segment
    events: int
    orders: int
    spend: float
    days_since_order: int | None
    favourite: str | None


@dataclass(frozen=True)
class LiveActivity:
    """What happened since the last nightly job, updated within seconds."""
    events: int = 0
    last_category: str | None = None


@dataclass(frozen=True)
class Recommendations:
    segment: Segment
    rung: Rung
    reason: str
    skus: list[str]


@dataclass(frozen=True)
class ModelRun:
    name: str
    recall: float
    popular_recall: float
    previous_recall: float | None
    is_live: bool
    note: str
    weights: dict = field(default_factory=dict, repr=False)
