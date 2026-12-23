"""Composition root: the only file that connects this service's adapters to its services."""
from dataclasses import dataclass
from pathlib import Path

from ..shared.config import Settings
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from ..shared.persistence.database import Database
from .adapters.offline_planner import OfflinePlanner
from .adapters.persistence.campaign_repository import SqlCampaignRepository
from .adapters.persistence.catalogue_repository import SqlAudienceRepository, SqlCatalogueRepository
from .adapters.persistence.seed_repository import seed
from .adapters.persistence.staff_repository import SqlStaffRepository
from .domain.repositories import CatalogueRepository
from .services.campaign_agent import CampaignAgent
from .services.release_service import ReleaseService
from .services.staff_service import StaffService
from .services.tools import build_toolbox

MIGRATIONS = Path(__file__).parent / "adapters" / "persistence" / "migrations"


@dataclass(frozen=True)
class CampaignServices:
    agent: CampaignAgent
    release: ReleaseService
    staff: StaffService
    catalogue: CatalogueRepository


def build_campaigns(settings: Settings) -> CampaignServices:
    database = Database(settings.campaigns_database, MIGRATIONS)
    seed(database, settings.demo_password)
    campaigns, catalogue = SqlCampaignRepository(database), SqlCatalogueRepository(database)
    gateway = LLMGateway(model_factory(settings).chat_hosts() or [OfflinePlanner()])
    agent = CampaignAgent(gateway, build_toolbox(catalogue, SqlAudienceRepository(database)), campaigns)
    return CampaignServices(agent, ReleaseService(campaigns), StaffService(SqlStaffRepository(database)), catalogue)
