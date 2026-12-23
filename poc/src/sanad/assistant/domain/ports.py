"""What the application needs, without saying who provides it."""
from abc import ABC, abstractmethod

from .models import Chunk, GoldenCase, Order


class IndexUnavailable(Exception):
    """The vector index did not answer."""


class VectorIndex(ABC):
    """Reads use the live index unless a name is given."""

    @abstractmethod
    def build(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> str: ...

    @abstractmethod
    def go_live(self, name: str) -> None: ...

    @abstractmethod
    def discard(self, name: str) -> None: ...

    @abstractmethod
    def known_vectors(self, model: str) -> dict[str, list[float]]: ...

    @abstractmethod
    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int, name: str | None = None, minimum: float = 0.0) -> list[Chunk]: ...

    @abstractmethod
    def in_force(self, language: str, date: str, name: str | None = None) -> list[Chunk]: ...


class PolicyStore(ABC):
    """The folder where the Policy Team puts its documents."""

    @abstractmethod
    def documents(self) -> dict[str, str]: ...

    @abstractmethod
    def save(self, name: str, text: str) -> None: ...

    @abstractmethod
    def remove(self, name: str) -> None: ...


class Reranker(ABC):
    """Scores from 0 to 1, so one minimum works for every re-ranker."""
    name: str
    minimum: float                                 # clauses below this are dropped; each model has its own scale

    @abstractmethod
    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]: ...


class OrderReader(ABC):
    """Read-only by design: there is no method that changes an order."""

    @abstractmethod
    def get_order(self, order_id: str, customer_id: str) -> Order | None: ...


class GoldenSet(ABC):
    """Where mistakes from real chats wait to be tested again. The release gate reads the same place."""

    @abstractmethod
    def add(self, case: GoldenCase) -> None: ...
