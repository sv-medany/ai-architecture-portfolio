"""What this service needs, without saying who provides it."""
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import datetime

from .models import CustomerFacts, Event, LiveActivity, ModelRun, Profile, Segment

Vectors = dict[str, list[float]]


class EventStream(ABC):
    """Kafka. Events wait here if the consumer is down, so none are lost."""

    @abstractmethod
    def publish(self, events: Iterable[Event]) -> None: ...

    @abstractmethod
    def read(self, limit: int) -> list[Event]: ...

    @abstractmethod
    def done(self) -> None:
        """Marks what was read as safely stored."""

    @abstractmethod
    def rewind(self) -> None:
        """Goes back, so the same events are read again."""


class CustomerStore(ABC):
    """The analytics side. Pages never read it."""

    @abstractmethod
    def add(self, events: list[Event]) -> None: ...

    @abstractmethod
    def facts(self, now: datetime) -> list[CustomerFacts]: ...

    @abstractmethod
    def interactions(self, since: datetime, until: datetime) -> list[tuple[str, str, int]]:
        """Customer, product and weight: a view counts 1, a cart 3, an order 5."""

    @abstractmethod
    def save_profiles(self, profiles: list[Profile]) -> None: ...

    @abstractmethod
    def profiles(self) -> list[Profile]: ...

    @abstractmethod
    def add_run(self, run: ModelRun) -> None: ...

    @abstractmethod
    def runs(self, limit: int) -> list[ModelRun]:
        """Newest first."""


class FeatureStore(ABC):
    """The serving side. Fast lookups for one customer."""

    @abstractmethod
    def publish(self, profiles: list[Profile], lists: dict[str, list[str]]) -> None:
        """Replaces last night's profiles and lists, and resets live activity."""

    @abstractmethod
    def profile(self, customer_id: str) -> Profile | None: ...

    @abstractmethod
    def top(self, segment: Segment | None) -> list[str]: ...

    @abstractmethod
    def note(self, events: list[Event]) -> None: ...

    @abstractmethod
    def live(self, customer_id: str) -> LiveActivity: ...


class VectorStore(ABC):
    @abstractmethod
    def go_live(self, run: str, customers: Vectors, products: Vectors) -> None:
        """Both sets switch together. Vectors from different runs must never meet."""

    @abstractmethod
    def nearest_products(self, customer_id: str, limit: int) -> list[str]: ...
