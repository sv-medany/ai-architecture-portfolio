"""Stand-ins that need no server. Same behaviour, so tests and offline runs use the real services."""
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import datetime

from ..domain.models import CustomerFacts, Event, Kind, LiveActivity, ModelRun, Profile, Segment
from ..domain.ports import CustomerStore, EventStream, FeatureStore, Vectors, VectorStore

WEIGHT = {Kind.VIEW: 1, Kind.CART: 3, Kind.PURCHASE: 5}


class MemoryStream(EventStream):
    def __init__(self):
        self.waiting: list[Event] = []
        self.taken = 0

    def publish(self, events: Iterable[Event]) -> None:
        self.waiting.extend(events)

    def read(self, limit: int) -> list[Event]:
        self.taken = min(limit, len(self.waiting))
        return self.waiting[: self.taken]

    def done(self) -> None:
        del self.waiting[: self.taken]

    def rewind(self) -> None:
        self.taken = 0


class MemoryCustomerStore(CustomerStore):
    def __init__(self):
        self.events: dict[str, Event] = {}
        self.saved: list[Profile] = []
        self.model_runs: list[ModelRun] = []

    def add(self, events: list[Event]) -> None:
        self.events.update({e.id: e for e in events})

    def facts(self, now: datetime) -> list[CustomerFacts]:
        by_customer = defaultdict(list)
        for event in self.events.values():
            if event.at < now:
                by_customer[event.customer_id].append(event)
        found = []
        for customer, events in sorted(by_customer.items()):
            orders = [e for e in events if e.kind == Kind.PURCHASE]
            found.append(CustomerFacts(customer, len(events), len(orders), sum(e.amount for e in orders), (now - max(e.at for e in orders)).days if orders else None,
                                       (now - min(e.at for e in events)).days, dict(Counter(e.category for e in events))))
        return found

    def interactions(self, since: datetime, until: datetime) -> list[tuple[str, str, int]]:
        points: Counter = Counter()
        for event in self.events.values():
            if since <= event.at < until:
                points[event.customer_id, event.sku] += WEIGHT[event.kind]
        return [(customer, sku, weight) for (customer, sku), weight in sorted(points.items())]

    def save_profiles(self, profiles: list[Profile]) -> None:
        self.saved = sorted(profiles, key=lambda p: p.customer_id)

    def profiles(self) -> list[Profile]:
        return self.saved

    def add_run(self, run: ModelRun) -> None:
        self.model_runs.insert(0, run)

    def runs(self, limit: int) -> list[ModelRun]:
        return self.model_runs[:limit]


class MemoryFeatures(FeatureStore):
    def __init__(self):
        self.people: dict[str, Profile] = {}
        self.lists: dict[str, list[str]] = {}
        self.activity: dict[str, LiveActivity] = {}

    def publish(self, profiles: list[Profile], lists: dict[str, list[str]]) -> None:
        self.people, self.lists, self.activity = {p.customer_id: p for p in profiles}, lists, {}

    def profile(self, customer_id: str) -> Profile | None:
        return self.people.get(customer_id)

    def top(self, segment: Segment | None) -> list[str]:
        return list(self.lists.get(segment.value if segment else "popular", []))

    def note(self, events: list[Event]) -> None:
        for event in events:
            self.activity[event.customer_id] = LiveActivity(self.live(event.customer_id).events + 1, event.category)

    def live(self, customer_id: str) -> LiveActivity:
        return self.activity.get(customer_id, LiveActivity())


class MemoryVectors(VectorStore):
    def __init__(self):
        self.customers: Vectors = {}
        self.products: Vectors = {}

    def go_live(self, run: str, customers: Vectors, products: Vectors) -> None:
        self.customers, self.products = customers, products

    def nearest_products(self, customer_id: str, limit: int) -> list[str]:
        mine = self.customers.get(customer_id)
        if mine is None:
            return []
        return sorted(self.products, key=lambda sku: -sum(a * b for a, b in zip(mine, self.products[sku], strict=True)))[:limit]
