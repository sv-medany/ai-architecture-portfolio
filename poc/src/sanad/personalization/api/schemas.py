"""What the API accepts and returns."""
from pydantic import BaseModel, ConfigDict, Field

from ..domain.models import Kind


class EventForm(BaseModel):
    customer_id: str = Field(min_length=1, max_length=64)
    kind: Kind
    sku: str


class FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RecommendationsView(FromDomain):
    segment: str
    rung: str
    reason: str
    skus: list[str]


class SegmentSizeView(FromDomain):
    name: str
    rule: str
    customers: int


class ProfileView(FromDomain):
    customer_id: str
    segment: str
    events: int
    orders: int
    spend: float
    days_since_order: int | None
    favourite: str | None


class ModelRunView(FromDomain):
    name: str
    recall: float
    popular_recall: float
    previous_recall: float | None
    is_live: bool
    note: str


class OverviewView(FromDomain):
    segments: list[SegmentSizeView]
    rungs: dict[str, int]
    customers: list[ProfileView]
    runs: list[ModelRunView]
