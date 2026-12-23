"""What the API accepts and returns."""
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation: str = Field(default="main", min_length=1, max_length=64)


class TraceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question: str
    roads: list[str]
    confidence: float | None
    decided_by: str | None
    query: str | None
    policy_date: str | None
    sources: list[str]
    scores: list[float]
    deadlines: list[str]
    model: str | None
    problems: list[str]
    ms: int


class ChatResponse(BaseModel):
    answer: str
    trace: TraceView


class IngestionStepView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    ok: bool
    seconds: float
    detail: str


class IngestionRunView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str
    clauses: int
    embedded: int
    seconds: float
    note: str
    steps: list[IngestionStepView] = []


class PolicyStatusView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    live: dict[str, int]
    runs: list[IngestionRunView]


class LoginForm(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class EditorView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str


class PolicyUpload(BaseModel):
    text: str = Field(min_length=1, max_length=100_000)


class PublishedView(BaseModel):
    document: str


class PolicyChangeView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document: str
    action: str
    editor: str
    at: str


class DeskView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    documents: list[str]
    changes: list[PolicyChangeView]
