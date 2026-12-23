from dataclasses import dataclass, field
from enum import StrEnum

from ...shared.llm.models import Message


class VersionStatus(StrEnum):
    DRAFT = "draft"
    WAITING_FOR_LEAD = "waiting_for_lead"
    LIVE = "live"
    REPLACED = "replaced"
    STOPPED = "stopped"


class Permission(StrEnum):
    DRAFT = "campaign.draft"
    APPROVE = "campaign.approve"
    APPROVE_BIG = "campaign.approve_big"
    STOP = "campaign.stop"


@dataclass(frozen=True)
class Staff:
    id: str
    username: str
    full_name: str
    role: str
    category: str | None
    permissions: frozenset[str]

    def may(self, permission: Permission) -> bool:
        return permission in self.permissions


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    category: str
    stock: int
    price: float
    cost: float

    def margin_after(self, discount: int) -> float:
        """Share of the discounted price that is left after paying for the product."""
        price = self.price * (1 - discount / 100)
        return (price - self.cost) / price


@dataclass
class Brief:
    """What the manager has decided so far. Kept as fields, so chat history can't change it."""
    goal: str = ""
    segment: str = ""
    discount: int = 0
    must_include: list[str] = field(default_factory=list)
    must_leave_out: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Approval:
    step: str                        # manager or lead
    staff_id: str


@dataclass
class Draft:
    version: int
    products: list[str]
    discount: int
    segment: str
    audience: int
    message_ar: str
    message_en: str
    status: VersionStatus = VersionStatus.DRAFT
    approvals: list[Approval] = field(default_factory=list)


@dataclass
class Campaign:
    """One campaign and the conversation that built it. A manager can come back to it tomorrow."""
    id: str
    manager_id: str
    category: str
    brief: Brief = field(default_factory=Brief)
    draft: Draft | None = None                     # the newest version
    messages: list[Message] = field(default_factory=list)
    live_version: int | None = None                # what customers see now; can be older than the draft


@dataclass(frozen=True)
class CampaignSummary:
    id: str
    goal: str
    category: str
    manager: str
    version: int | None
    status: str | None
    live_version: int | None


@dataclass(frozen=True)
class LiveOffer:
    """What the shop may know about a campaign: only what customers will see."""
    campaign_id: str
    segment: str
    discount: int
    message_ar: str
    message_en: str
    products: list[str]
