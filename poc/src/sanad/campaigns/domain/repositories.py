"""What must be stored or read. How it is done belongs in adapters/persistence."""
from abc import ABC, abstractmethod

from .models import Campaign, CampaignSummary, LiveOffer, Product, Staff


class CampaignRepository(ABC):
    @abstractmethod
    def get(self, campaign_id: str) -> Campaign | None: ...

    @abstractmethod
    def save(self, campaign: Campaign) -> None: ...

    @abstractmethod
    def stop(self, campaign_id: str) -> None: ...

    @abstractmethod
    def of_manager(self, manager_id: str) -> list[CampaignSummary]: ...

    @abstractmethod
    def for_lead(self) -> list[CampaignSummary]: ...

    @abstractmethod
    def live_offers(self) -> list[LiveOffer]: ...


class StaffRepository(ABC):
    """Only finds people who still work here."""

    @abstractmethod
    def by_id(self, staff_id: str) -> Staff | None: ...

    @abstractmethod
    def by_username(self, username: str) -> tuple[Staff, str] | None:
        """Returns the person and their password hash."""


class CatalogueRepository(ABC):
    """Read-only, and always limited to one category."""

    @abstractmethod
    def search(self, category: str, words: str) -> list[Product]: ...

    @abstractmethod
    def get(self, category: str, skus: list[str]) -> list[Product]: ...


class AudienceRepository(ABC):
    """Returns numbers, never names."""

    @abstractmethod
    def segments(self) -> list[str]: ...

    @abstractmethod
    def count(self, segment: str) -> int: ...
