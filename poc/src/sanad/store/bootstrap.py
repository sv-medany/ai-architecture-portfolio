"""Composition root: the only file that connects this service's adapters to its services."""
from dataclasses import dataclass

from ..shared.config import Settings
from .adapters.demo_repositories import DemoCustomers, DemoItems
from .adapters.http_services import CampaignServiceOffers, HttpServiceMonitor, PersonalizationService
from .services.home_service import HomeService
from .services.system_service import SystemService


@dataclass(frozen=True)
class StoreServices:
    home: HomeService
    system: SystemService


def build_store(settings: Settings) -> StoreServices:
    questions = {
        "Customer assistant": (f"{settings.assistant_url}/policies", {}),
        "Campaign service": (f"{settings.campaigns_url}/campaigns/live", {"x-store-key": settings.store_key}),
    }
    questions["Recommendations"] = (f"{settings.personalization_url}/health", {})
    if settings.qdrant_url != ":memory:":
        questions["Qdrant"] = (f"{settings.qdrant_url}/readyz", {})
    if settings.mode == "ollama":
        questions["Local model (Ollama)"] = (f"{settings.ollama_url}/api/version", {})
    home = HomeService(DemoItems(), DemoCustomers(), CampaignServiceOffers(settings.campaigns_url, settings.store_key), PersonalizationService(settings.personalization_url, settings.store_key))
    return StoreServices(home, SystemService(HttpServiceMonitor(questions)))
