"""Online path. Reads prepared answers only, so the page stays fast."""
from ..domain.ladder import WHY, rung_for
from ..domain.models import Recommendations, Rung, Segment
from ..domain.ports import FeatureStore, VectorStore

SHOWN = 10


class RecommendService:
    def __init__(self, features: FeatureStore, vectors: VectorStore, category_of: dict[str, str], sold_out: set[str]):
        self.features, self.vectors, self.category_of, self.sold_out = features, vectors, category_of, sold_out

    def for_customer(self, customer_id: str) -> Recommendations:
        profile, live = self.features.profile(customer_id), self.features.live(customer_id)
        segment, rung = profile.segment if profile else Segment.NEW, rung_for(profile, live)
        skus = self.vectors.nearest_products(customer_id, SHOWN + len(self.sold_out)) if rung == Rung.PERSONAL else []
        if rung == Rung.PERSONAL and not skus:                             # no model yet: one step down the ladder
            rung = Rung.SEGMENT
        if rung == Rung.SEGMENT:
            skus = self.features.top(segment)
        if not skus:
            rung, skus = Rung.POPULAR, self.features.top(None)
        skus = [sku for sku in skus if sku not in self.sold_out]
        if live.last_category and rung != Rung.POPULAR:                    # react to this visit straight away
            skus.sort(key=lambda sku: self.category_of.get(sku) != live.last_category)
        return Recommendations(segment, rung, WHY[rung], skus[:SHOWN])
