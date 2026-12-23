from abc import ABC, abstractmethod

from .models import Advice, Item, Offer, ServiceState


class OfferReader(ABC):
    @abstractmethod
    def live(self) -> list[Offer]:
        """Returns nothing if the campaign service is down, so the shop keeps working at normal prices."""


class Recommender(ABC):
    @abstractmethod
    def advice(self, customer_id: str) -> Advice:
        """Returns NO_ADVICE if the service is down, so the shop keeps working."""

    @abstractmethod
    def record(self, customer_id: str, kind: str, sku: str) -> bool: ...

    @abstractmethod
    def overview(self) -> dict | None: ...


class ItemRepository(ABC):
    @abstractmethod
    def all(self) -> list[Item]: ...


class CustomerRepository(ABC):
    @abstractmethod
    def name(self, customer_id: str) -> str | None: ...


class ServiceMonitor(ABC):
    @abstractmethod
    def check(self) -> list[ServiceState]: ...
