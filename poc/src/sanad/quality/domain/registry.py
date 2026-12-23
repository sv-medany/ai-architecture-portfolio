from abc import ABC, abstractmethod

from .models import ReleaseRecord


class ReleaseRegistry(ABC):
    @abstractmethod
    def add(self, record: ReleaseRecord) -> None: ...

    @abstractmethod
    def history(self, setup: str) -> list[ReleaseRecord]:
        """Newest first."""

    def last_released(self, setup: str) -> ReleaseRecord | None:
        return next((r for r in self.history(setup) if r.released), None)
