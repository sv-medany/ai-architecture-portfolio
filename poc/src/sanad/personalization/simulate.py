"""Makes up four months of shop history, the same every time. Run: python -m sanad.personalization.simulate"""
import random
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

from ..shared.config import Settings
from ..shared.demo_data import CATEGORIES, PRODUCTS
from .domain.models import Event, Kind

# How each type of customer behaves: share of customers, days since they were last active, orders, visits.
TYPES = {"loyal": (0.25, (0, 20), (3, 7), (8, 16)), "regular": (0.30, (0, 60), (1, 2), (4, 9)), "at risk": (0.20, (95, 118), (1, 4), (3, 8)), "new": (0.25, (0, 25), (0, 0), (1, 3))}
# The people in the demo. Huda has never visited, so she has no history at all.
CAST = {"c1": ("loyal", "sports"), "c2": ("new", "electronics"), "c3": ("at risk", "home")}


def history(now: datetime, customers: int = 400) -> Iterator[Event]:
    chance = random.Random(42)
    people = list(CAST.items())
    for n in range(customers):
        kind = chance.choices(list(TYPES), [share for share, *_ in TYPES.values()])[0]
        people.append((f"p{n:03}", (kind, chance.choice(CATEGORIES))))
    for customer, (kind, favourite) in people:
        _, quiet, orders, visits = TYPES[kind]
        newest = now - timedelta(days=chance.uniform(*quiet), minutes=5)
        reach = 118 - (now - newest).days if kind != "loyal" else 70
        days = sorted([0.0, *(chance.uniform(0, max(reach, 1)) for _ in range(chance.randint(*visits)))])
        buying = set(days[: chance.randint(*orders)])                      # the most recent visits end in an order
        for visit, back in enumerate(days):
            at = newest - timedelta(days=back)
            for look in range(chance.randint(2, 4)):
                sku, category, price = _pick(chance, favourite)
                yield Event(f"{customer}-{visit}-{look}", customer, Kind.VIEW, sku, category, 0, at + timedelta(minutes=look))
            if back in buying:
                yield Event(f"{customer}-{visit}-cart", customer, Kind.CART, sku, category, 0, at + timedelta(minutes=4))
                yield Event(f"{customer}-{visit}-order", customer, Kind.PURCHASE, sku, category, price, at + timedelta(minutes=5))


def main() -> None:
    from .bootstrap import build_personalization
    services = build_personalization(Settings())
    if services.job.store.facts(datetime.now(UTC)):
        print("The customer store already has events, so nothing was added")
        return
    events = list(history(datetime.now(UTC)))
    services.stream.publish(events)
    print(f"Sent {len(events)} shop events to the stream", flush=True)
    end = time.monotonic() + 120
    while (stored := sum(c.events for c in services.job.store.facts(datetime.now(UTC)))) < len(events):
        if time.monotonic() > end:
            sys.exit(f"Only {stored} were stored. Is the event worker running?")
        time.sleep(1)
    print("Every event is stored")


def _pick(chance: random.Random, favourite: str) -> tuple[str, str, float]:
    """Seven times in ten people choose from their favourite category."""
    pool = [(sku, category, price) for sku, _, category, stock, price, _, _ in PRODUCTS if stock > 20 and (category == favourite or chance.random() < 0.15)]
    return chance.choice(pool)


if __name__ == "__main__":
    main()
