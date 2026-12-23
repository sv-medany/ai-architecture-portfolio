"""The things Sanad works with."""
from dataclasses import dataclass, field
from enum import StrEnum


@dataclass(frozen=True)
class Chunk:
    """One policy clause, with the dates it applies to."""
    id: str
    text: str
    language: str
    effective_from: str
    effective_to: str
    score: float = 0.0

    def in_force(self, date: str) -> bool:
        return self.effective_from <= date <= self.effective_to   # ISO dates sort correctly as text

    @property
    def document(self) -> str:
        return self.id.partition("#")[0].rpartition("-v")[0]

    @property
    def version(self) -> int:
        return int(self.id.partition("#")[0].rpartition("-v")[2])

    @property
    def body(self) -> str:
        """The clause without its heading."""
        return self.text.partition("\n")[2].replace("\n", " ")


@dataclass(frozen=True)
class Order:
    id: str
    item: str
    status: str
    bought: str


@dataclass(frozen=True)
class Turn:
    question: str
    answer: str


@dataclass
class PinnedFacts:
    """Facts that must survive a long chat. A new value replaces the old one."""
    order_id: str | None = None
    product: str | None = None


@dataclass
class ConversationState:
    """What is stored for a conversation besides its turns."""
    pinned: PinnedFacts = field(default_factory=PinnedFacts)
    summary: str = ""


@dataclass
class Memory:
    """What the next answer may use: pinned facts, a summary and the latest turns."""
    pinned: PinnedFacts = field(default_factory=PinnedFacts)
    summary: str = ""
    recent: list[Turn] = field(default_factory=list)


@dataclass
class Trace:
    """One record per step, for the demo page, the evals and monitoring."""
    question: str
    roads: list[str] = field(default_factory=lambda: ["blocked"])
    confidence: float | None = None
    decided_by: str | None = None
    query: str | None = None
    policy_date: str | None = None
    sources: list[str] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    deadlines: list[str] = field(default_factory=list)
    model: str | None = None
    problems: list[str] = field(default_factory=list)
    ms: int = 0


@dataclass(frozen=True)
class ChatContext:
    """Who is asking and when. The customer ID always comes from a verified token."""
    customer_id: str
    conversation: str
    today: str


@dataclass(frozen=True)
class Reply:
    answer: str
    trace: Trace


class RunStatus(StrEnum):
    LIVE = "live"
    REJECTED = "rejected"


@dataclass(frozen=True)
class IngestionStep:
    name: str
    ok: bool
    seconds: float
    detail: str


@dataclass(frozen=True)
class IngestionRun:
    """What happened when the policies last changed."""
    fingerprint: str                 # identifies this exact set of documents
    status: RunStatus
    clauses: int
    embedded: int                    # clauses that were new; the rest were reused
    seconds: float
    note: str
    steps: list[IngestionStep] = field(default_factory=list)


@dataclass(frozen=True)
class PolicyEditor:
    """A member of the policy team. Only they can publish documents."""
    id: str
    username: str
    full_name: str


@dataclass(frozen=True)
class PolicyChange:
    document: str
    action: str                      # published or withdrawn
    editor: str
    at: str


@dataclass(frozen=True)
class IndexCheck:
    """A question that must find the right clause before a new index goes live."""
    question: str
    language: str
    must_find: str
