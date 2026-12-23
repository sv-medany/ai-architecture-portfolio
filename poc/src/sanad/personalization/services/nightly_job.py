"""The nightly job. Each step reads and writes stores only, so Airflow can retry any step on its own."""
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from ..domain.models import CustomerFacts, ModelRun, Profile, Segment
from ..domain.ports import CustomerStore, FeatureStore, VectorStore
from ..domain.segmentation import segment_of
from .two_tower import TwoTower

TEST_DAYS = 14                       # the model is tested on days it has never seen
TRAIN_DAYS = 30
LIST_DAYS = 180                      # long enough to include customers who stopped coming
SHOWN = 5


class NightlyJob:
    def __init__(self, store: CustomerStore, features: FeatureStore, vectors: VectorStore, products: list[tuple[str, str, float]], clock: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self.store, self.features, self.vectors, self.model, self.clock = store, features, vectors, TwoTower(products), clock

    def score_customers(self) -> dict[str, int]:
        """Step 1: work out every customer's segment."""
        profiles = [self._profile(facts) for facts in self.store.facts(self.clock())]
        if not profiles:
            raise RuntimeError("There are no shop events, so yesterday's results stay in use")
        self.store.save_profiles(profiles)
        return dict(Counter(p.segment.value for p in profiles))

    def publish_lists(self) -> dict[str, list[str]]:
        """Step 2: rank products for everyone and for each segment, then copy the results to the serving side."""
        profiles = {p.customer_id: p for p in self.store.profiles()}
        now, points = self.clock(), defaultdict(Counter)
        for customer, sku, weight in self.store.interactions(now - timedelta(days=LIST_DAYS), now):
            points["popular"][sku] += weight
            if customer in profiles:
                points[profiles[customer].segment.value][sku] += weight
        lists = {name: [sku for sku, _ in counter.most_common(12)] for name, counter in points.items()}
        self.features.publish(list(profiles.values()), lists)
        return lists

    def train_model(self) -> ModelRun:
        """Step 3: train, test on unseen days, and go live only if it beats both the old model and the popular list."""
        now = self.clock()
        test_start, train_start = now - timedelta(days=TEST_DAYS), now - timedelta(days=TEST_DAYS + TRAIN_DAYS)
        weights = self.model.train(self.store.facts(train_start), self.store.interactions(train_start, test_start))
        before_test, wanted = self.store.facts(test_start), self._chosen_products(test_start, now)
        recall = _recall(self.model.best(weights, before_test, SHOWN), wanted)
        popular = [sku for sku, _ in Counter({s: 0 for s in self.model.skus} | self._popularity(train_start, test_start)).most_common(SHOWN)]
        popular_recall = _recall({c.customer_id: popular for c in before_test}, wanted)
        old = next((run for run in self.store.runs(20) if run.is_live and self.model.fits(run.weights)), None)
        old_recall = _recall(self.model.best(old.weights, before_test, SHOWN), wanted) if old else None
        is_better = recall > popular_recall and (old_recall is None or recall >= old_recall)
        name = f"{now:%Y%m%d-%H%M}-{uuid4().hex[:4]}"
        if is_better:
            customers = self.store.facts(now)
            self.vectors.go_live(name, self.model.customer_vectors(weights, customers), self.model.product_vectors(weights))
        note = "live: beats the popular list and is at least as good as the last model" if is_better else "kept the old one: this run was not better"
        run = ModelRun(name, round(recall, 3), round(popular_recall, 3), None if old_recall is None else round(old_recall, 3), is_better, note, weights)
        self.store.add_run(run)
        return run

    def _popularity(self, since: datetime, until: datetime) -> Counter:
        points: Counter = Counter()
        for _, sku, weight in self.store.interactions(since, until):
            points[sku] += weight
        return points

    def _chosen_products(self, since: datetime, until: datetime) -> dict[str, set[str]]:
        wanted = defaultdict(set)
        for customer, sku, weight in self.store.interactions(since, until):
            if weight >= 3:                                                # put in the cart or bought
                wanted[customer].add(sku)
        return wanted

    @staticmethod
    def _profile(facts: CustomerFacts) -> Profile:
        favourite = max(facts.by_category, key=facts.by_category.get) if facts.by_category else None
        return Profile(facts.customer_id, Segment(segment_of(facts)), facts.events, facts.orders, round(facts.spend, 2), facts.days_since_order, favourite)


def _recall(shown: dict[str, list[str]], wanted: dict[str, set[str]]) -> float:
    """Of the products customers went on to choose, how many were among the five we would have shown?"""
    shares = [len(set(shown[c]) & skus) / min(len(skus), SHOWN) for c, skus in wanted.items() if c in shown]
    return sum(shares) / len(shares) if shares else 0.0
