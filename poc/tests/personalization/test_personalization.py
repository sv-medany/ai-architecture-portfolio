"""The same story on in-memory stand-ins and, when they are running, on Kafka, ClickHouse, Redis and Qdrant."""
import os
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from sanad.personalization.bootstrap import build_personalization
from sanad.personalization.domain.models import Event, Kind, Rung, Segment
from sanad.personalization.simulate import history
from sanad.shared.config import Settings

NOW = datetime.now(UTC)
SERVERS = {name: os.getenv(f"SANAD_TEST_{name}", "") for name in ("KAFKA", "CLICKHOUSE", "REDIS", "QDRANT")}


@pytest.fixture(params=["memory", "servers"])
def shop(request):
    settings = Settings(mode="offline")
    if request.param == "servers":
        if not all(SERVERS.values()):
            pytest.skip("the servers are not running")
        settings = replace(settings, kafka_servers=SERVERS["KAFKA"], clickhouse_url=f"{SERVERS['CLICKHOUSE']}/t{uuid4().hex[:8]}", redis_url=SERVERS["REDIS"], qdrant_url=SERVERS["QDRANT"])
    services = build_personalization(settings)
    if request.param == "servers":
        services.job.features.db.flushdb()
        services.stream.group = services.stream.topic = f"test-{uuid4().hex[:8]}"
    return services


def drain(services, expected):
    stored, stop = 0, time.monotonic() + 20                               # Kafka needs a few seconds to let a consumer join
    while stored < expected and time.monotonic() < stop:
        stored += services.collect.run_once(2000)
    return stored


def act(services, customer, kind, sku, category="sports", times=1):
    services.stream.publish([Event(uuid4().hex, customer, kind, sku, category, 100 if kind == Kind.PURCHASE else 0, datetime.now(UTC)) for _ in range(times)])
    drain(services, times)


def test_the_whole_night_and_a_new_customers_first_day(shop):
    events = list(history(NOW, customers=150))
    shop.stream.publish(events)
    shop.stream.publish(events[:50])                                       # delivered twice
    drain(shop, len(events) + 50)
    assert sum(f.events for f in shop.job.store.facts(datetime.now(UTC))) == len(events)      # but counted once

    sizes = shop.job.score_customers()
    assert set(sizes) == {s.value for s in Segment}
    assert set(shop.job.publish_lists()) == {"popular", *sizes}
    run = shop.job.train_model()
    assert run.is_live and run.recall > run.popular_recall
    assert shop.overview.now().runs[0].name == run.name

    sara = shop.recommend.for_customer("c1")
    assert (sara.segment, sara.rung) == (Segment.LOYAL, Rung.PERSONAL) and "AUD-103" not in sara.skus      # sold out

    huda = shop.recommend.for_customer("huda")
    assert (huda.segment, huda.rung, huda.skus) == (Segment.NEW, Rung.POPULAR, [s for s in shop.job.features.top(None) if s != "AUD-103"][:10])
    act(shop, "huda", Kind.VIEW, "BAL-401", times=3)
    huda = shop.recommend.for_customer("huda")
    assert huda.rung == Rung.SEGMENT and shop.recommend.category_of[huda.skus[0]] == "sports"               # the same visit
    act(shop, "huda", Kind.VIEW, "MAT-403", times=6)
    act(shop, "huda", Kind.PURCHASE, "MAT-403")
    assert shop.recommend.for_customer("huda").rung == Rung.SEGMENT                                         # until tonight
    shop.job.score_customers(), shop.job.publish_lists(), shop.job.train_model()
    huda = shop.recommend.for_customer("huda")
    assert (huda.segment, huda.rung) == (Segment.REGULAR, Rung.PERSONAL)


def test_a_worse_model_never_goes_live(shop):
    events = list(history(NOW, customers=150))
    shop.stream.publish(events)
    drain(shop, len(events))
    good = shop.job.train_model()
    before = shop.job.vectors.nearest_products("c1", 5)
    shop.job.model.train = lambda customers, pairs: {name: [[0.0] * 16 for _ in tower] for name, tower in good.weights.items()}
    bad = shop.job.train_model()
    assert not bad.is_live and bad.previous_recall >= bad.recall
    assert shop.job.vectors.nearest_products("c1", 5) == before


def test_events_wait_while_the_customer_store_is_down(shop):
    act_time = datetime.now(UTC) - timedelta(minutes=1)
    shop.stream.publish([Event("only-one", "x", Kind.VIEW, "BAL-401", "sports", 0, act_time)])
    save, shop.collect.store.add = shop.collect.store.add, lambda events: (_ for _ in ()).throw(RuntimeError("ClickHouse is down"))
    with pytest.raises(RuntimeError):
        for _ in range(20):
            shop.collect.run_once()
    shop.collect.store.add = save
    assert drain(shop, 1) == 1 and shop.job.store.facts(datetime.now(UTC))[0].customer_id == "x"


def test_a_night_without_events_publishes_nothing(shop):
    with pytest.raises(RuntimeError):
        shop.job.score_customers()
