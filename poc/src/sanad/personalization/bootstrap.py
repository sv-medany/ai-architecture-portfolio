"""Composition root: the only file that connects this service's adapters to its services."""
from dataclasses import dataclass
from datetime import UTC, datetime

from ..shared.config import Settings
from ..shared.demo_data import PRODUCTS
from .domain.ports import CustomerStore, EventStream, FeatureStore, VectorStore
from .services.collect_service import CollectService
from .services.nightly_job import NightlyJob
from .services.overview_service import OverviewService
from .services.recommend_service import RecommendService

CATALOGUE = [(sku, category, price) for sku, _, category, _, price, _, _ in PRODUCTS]
SOLD_OUT = {sku for sku, _, _, stock, _, _, _ in PRODUCTS if stock <= 20}


@dataclass(frozen=True)
class PersonalizationServices:
    stream: EventStream
    collect: CollectService
    job: NightlyJob
    recommend: RecommendService
    overview: OverviewService


def build_personalization(settings: Settings) -> PersonalizationServices:
    stream, store, features, vectors = _servers(settings) if settings.kafka_servers else _in_memory()
    return PersonalizationServices(stream, CollectService(stream, store, features), NightlyJob(store, features, vectors, CATALOGUE),
                                   RecommendService(features, vectors, {sku: category for sku, category, _ in CATALOGUE}, SOLD_OUT), OverviewService(store))


def with_demo_history(services: PersonalizationServices, settings: Settings) -> PersonalizationServices:
    """Without servers there is no worker and no Airflow, so prepare the demo data here."""
    if not settings.kafka_servers:
        from .simulate import history
        services.stream.publish(history(datetime.now(UTC)))
        while services.collect.run_once():
            pass
        services.job.score_customers()
        services.job.publish_lists()
        services.job.train_model()
    return services


def _servers(settings: Settings) -> tuple[EventStream, CustomerStore, FeatureStore, VectorStore]:
    from .adapters.clickhouse.customer_store import ClickHouseCustomerStore
    from .adapters.kafka_stream import KafkaStream
    from .adapters.qdrant_vectors import QdrantVectors
    from .adapters.redis_features import RedisFeatures
    return KafkaStream(settings.kafka_servers), ClickHouseCustomerStore(settings.clickhouse_url), RedisFeatures(settings.redis_url), QdrantVectors(settings.qdrant_url)


def _in_memory() -> tuple[EventStream, CustomerStore, FeatureStore, VectorStore]:
    from .adapters.in_memory import MemoryCustomerStore, MemoryFeatures, MemoryStream, MemoryVectors
    return MemoryStream(), MemoryCustomerStore(), MemoryFeatures(), MemoryVectors()
