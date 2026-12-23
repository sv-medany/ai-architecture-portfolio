"""What must be stored. How it is stored belongs in adapters/persistence."""
from abc import ABC, abstractmethod

from .models import Cause, ConversationState, FoundBy, GoldenCase, GradedTurn, IngestionRun, PolicyChange, PolicyEditor, Review, Turn


class TurnRepository(ABC):
    @abstractmethod
    def add(self, conversation: str, customer_id: str, turn: Turn) -> int: ...

    @abstractmethod
    def latest(self, conversation: str, customer_id: str, limit: int) -> list[Turn]: ...

    @abstractmethod
    def questions_before_latest(self, conversation: str, customer_id: str, limit: int) -> list[str]: ...

    @abstractmethod
    def delete_customer(self, customer_id: str) -> None: ...


class ConversationRepository(ABC):
    @abstractmethod
    def get(self, conversation: str, customer_id: str) -> ConversationState: ...

    @abstractmethod
    def save(self, conversation: str, customer_id: str, state: ConversationState) -> None: ...

    @abstractmethod
    def delete_customer(self, customer_id: str) -> None: ...


class IngestionRunRepository(ABC):
    @abstractmethod
    def add(self, run: IngestionRun) -> None: ...

    @abstractmethod
    def latest(self, limit: int = 1) -> list[IngestionRun]: ...


class PolicyEditorRepository(ABC):
    @abstractmethod
    def by_id(self, editor_id: str) -> PolicyEditor | None: ...

    @abstractmethod
    def by_username(self, username: str) -> tuple[PolicyEditor, str] | None: ...


class PolicyChangeRepository(ABC):
    """Who changed which document. Lines are only ever added."""

    @abstractmethod
    def add(self, document: str, action: str, editor_id: str) -> None: ...

    @abstractmethod
    def latest(self, limit: int) -> list[PolicyChange]: ...


class FeedbackRepository(ABC):
    @abstractmethod
    def rate(self, turn: int, customer_id: str, helpful: bool) -> bool:
        """False when this is not the customer's own answer."""


class ReviewRepository(ABC):
    """Bad answers that wait for a person."""

    @abstractmethod
    def open(self, turn: int, found_by: FoundBy, detail: str) -> None:
        """An answer is reviewed once, however many people complain."""

    @abstractmethod
    def waiting(self, limit: int) -> list[Review]: ...

    @abstractmethod
    def close(self, turn: int, cause: Cause, editor_id: str) -> bool: ...

    @abstractmethod
    def as_case(self, turn: int, source: str, must_say: str) -> GoldenCase | None:
        """The questions that led to this answer, ready to be asked again."""


class GradeRepository(ABC):
    """The nightly judge's scores."""

    @abstractmethod
    def not_graded(self, hours: int) -> list[GradedTurn]: ...

    @abstractmethod
    def add(self, turn: int, supported: bool, correct: bool, reason: str, judge: str) -> None: ...

    @abstractmethod
    def supported_share(self, days: int) -> tuple[float, int]:
        """The share of supported answers, and how many were graded."""
