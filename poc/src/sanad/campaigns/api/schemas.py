"""What the API accepts and returns."""
from pydantic import BaseModel, ConfigDict, Field


class LoginForm(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class ManagerMessage(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ApprovalForm(BaseModel):
    version: int = Field(ge=1, description="The exact version that was reviewed")


class FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class StaffView(FromDomain):
    full_name: str
    role: str
    category: str | None
    permissions: set[str]


class ProductView(FromDomain):
    sku: str
    name: str
    stock: int
    price: float


class BriefView(FromDomain):
    goal: str
    segment: str
    discount: int
    must_include: list[str]
    must_leave_out: list[str]


class DraftView(FromDomain):
    version: int
    products: list[str]
    discount: int
    segment: str
    audience: int
    message_ar: str
    message_en: str
    status: str


class MessageView(FromDomain):
    role: str
    content: str


class CampaignView(FromDomain):
    id: str
    category: str
    brief: BriefView
    draft: DraftView | None
    live_version: int | None
    messages: list[MessageView]
    catalogue: list[ProductView] = []


class SummaryView(FromDomain):
    id: str
    goal: str
    category: str
    manager: str
    version: int | None
    status: str | None
    live_version: int | None


class AgentReplyView(BaseModel):
    reply: str
    tools_used: list[str]
    campaign: CampaignView


class LiveOfferView(FromDomain):
    campaign_id: str
    segment: str
    discount: int
    message_ar: str
    message_en: str
    products: list[str]
