"""Composition root: the only file that connects this service's adapters to its services."""
import json
from dataclasses import dataclass
from pathlib import Path

from ..shared.config import Settings
from ..shared.dates import today_in_riyadh
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from ..shared.persistence.database import Database
from .adapters.persistence.conversation_repository import SqlConversationRepository
from .adapters.persistence.ingestion_run_repository import SqlIngestionRunRepository
from .adapters.persistence.turn_repository import SqlTurnRepository
from .adapters.persistence.policy_editor_repository import SqlPolicyChangeRepository, SqlPolicyEditorRepository, seed_editors
from .adapters.policy_folder import PolicyFolder
from .adapters.ranking.coverage import CoverageReranker
from .adapters.ranking.factory import reranker
from .adapters.tools.demo_orders import DemoOrders
from .adapters.vector.qdrant_index import QdrantIndex
from .domain.models import IndexCheck
from .domain.ports import Reranker
from .services.assistant_service import AssistantService
from .services.ingestion_service import IngestionService
from .services.intent_router import ModelRouter, RuleRouter
from .services.memory_service import MemoryService
from .services.policy_desk_service import PolicyDeskService
from .services.policy_status_service import PolicyStatusService
from .services.retrieval_service import RetrievalService

MIGRATIONS = Path(__file__).parent / "adapters" / "persistence" / "migrations"


@dataclass(frozen=True)
class AssistantServices:
    assistant: AssistantService
    ingestion: IngestionService
    policies: PolicyStatusService
    desk: PolicyDeskService


def build_services(settings: Settings) -> AssistantServices:
    models, index = model_factory(settings), QdrantIndex(settings.qdrant_url)
    database = Database(settings.assistant_database, MIGRATIONS)
    seed_editors(database, settings.demo_password)
    embedder, gateway, runs = models.embedder(), LLMGateway(models.chat_hosts()), SqlIngestionRunRepository(database)
    store = PolicyFolder(settings.policies)
    ranker, simple, rules = reranker(settings), CoverageReranker(), RuleRouter()
    router = ModelRouter(gateway, rules, settings.minimum_confidence) if gateway.hosts else rules
    checks = [IndexCheck(**check) for check in json.loads((settings.policies.parent / "index_checks.json").read_text(encoding="utf-8"))]
    return AssistantServices(
        AssistantService(
            router=router,
            retrieve=RetrievalService(embedder, index, ranker, minimum(settings, ranker)),
            orders=DemoOrders(),
            memory=MemoryService(SqlConversationRepository(database), SqlTurnRepository(database)),
            gateway=gateway),
        # The gate uses the simple re-ranker, so testing an index doesn't slow down customers.
        IngestionService(store, embedder, index, RetrievalService(embedder, index, simple, minimum(settings, simple)), runs, checks),
        PolicyStatusService(index, runs),
        PolicyDeskService(store, SqlPolicyEditorRepository(database), SqlPolicyChangeRepository(database)))


def minimum(settings: Settings, ranker: Reranker) -> float:
    return ranker.minimum if settings.minimum_relevance is None else settings.minimum_relevance


def build_assistant(settings: Settings) -> AssistantService:
    return with_policies(build_services(settings), settings).assistant


def with_policies(services: AssistantServices, settings: Settings) -> AssistantServices:
    """Without a Qdrant server there is no separate worker, so load the policies here."""
    if settings.qdrant_url == ":memory:":
        services.ingestion.run_if_changed(today_in_riyadh())
    return services
