"""What must be stored. How it is stored belongs in adapters/persistence."""
from abc import ABC, abstractmethod

from .models import ConversationState, IngestionRun, PolicyChange, PolicyEditor, Turn


class TurnRepository(ABC):
    @abstractmethod
    def add(self, conversation: str, customer_id: str, turn: Turn) -> None: ...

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
