"""A small two-tower model. One tower turns a customer into a vector, the other a product. Close means a good match."""
import numpy as np

from ..domain.models import CustomerFacts, Segment
from ..domain.segmentation import segment_of

SIZE, STEPS, RATE, KEEP_SMALL = 16, 300, 0.05, 1e-3


class TwoTower:
    def __init__(self, products: list[tuple[str, str, float]]):
        """Products are (sku, category, price)."""
        self.skus = [sku for sku, _, _ in products]
        self.categories = sorted({category for _, category, _ in products})
        prices = np.log([price for _, _, price in products])
        level = (prices - prices.mean()) / prices.std()
        self.product_facts = np.array([[*(sku == s for s in self.skus), *(category == c for c in self.categories), level[n]] for n, (sku, category, _) in enumerate(products)], float)

    def customer_facts(self, facts: CustomerFacts) -> list[float]:
        total = sum(facts.by_category.values()) or 1
        segment = segment_of(facts)
        return [*(facts.by_category.get(c, 0) / total for c in self.categories), *(float(segment == s) for s in Segment), 1.0]

    def train(self, customers: list[CustomerFacts], pairs: list[tuple[str, str, int]]) -> dict:
        """Learns to put each customer near the products they went on to choose."""
        rows = {c.customer_id: n for n, c in enumerate(customers)}
        known = [(rows[c], self.skus.index(s), weight) for c, s, weight in pairs if c in rows and s in self.skus]
        people = np.array([self.customer_facts(c) for c in customers])[[k[0] for k in known]]
        chosen, weight = np.array([k[1] for k in known]), np.array([k[2] for k in known], float)
        weight /= weight.sum()
        random = np.random.default_rng(7)
        towers = [random.normal(0, 0.1, (people.shape[1], SIZE)), random.normal(0, 0.1, (self.product_facts.shape[1], SIZE))]
        mean, spread = [np.zeros_like(t) for t in towers], [np.zeros_like(t) for t in towers]
        for step in range(1, STEPS + 1):
            left, right = people @ towers[0], self.product_facts @ towers[1]
            scores = left @ right.T
            guess = np.exp(scores - scores.max(axis=1, keepdims=True))
            guess /= guess.sum(axis=1, keepdims=True)
            guess[np.arange(len(chosen)), chosen] -= 1                     # how wrong each guess was
            error = guess * weight[:, None]
            slopes = [people.T @ (error @ right) + KEEP_SMALL * towers[0], self.product_facts.T @ (error.T @ left) + KEEP_SMALL * towers[1]]
            for n, slope in enumerate(slopes):                             # Adam
                mean[n] = 0.9 * mean[n] + 0.1 * slope
                spread[n] = 0.999 * spread[n] + 0.001 * slope**2
                towers[n] -= RATE * (mean[n] / (1 - 0.9**step)) / (np.sqrt(spread[n] / (1 - 0.999**step)) + 1e-8)
        return {"customer": towers[0].tolist(), "product": towers[1].tolist()}

    def fits(self, weights: dict) -> bool:
        return bool(weights) and len(weights["product"]) == self.product_facts.shape[1] and len(weights["customer"]) == len(self.categories) + len(Segment) + 1

    def customer_vectors(self, weights: dict, customers: list[CustomerFacts]) -> dict[str, list[float]]:
        vectors = np.array([self.customer_facts(c) for c in customers]) @ np.array(weights["customer"])
        return {c.customer_id: v.tolist() for c, v in zip(customers, vectors, strict=True)}

    def product_vectors(self, weights: dict) -> dict[str, list[float]]:
        return dict(zip(self.skus, (self.product_facts @ np.array(weights["product"])).tolist(), strict=True))

    def best(self, weights: dict, customers: list[CustomerFacts], limit: int) -> dict[str, list[str]]:
        products = np.array(list(self.product_vectors(weights).values()))
        return {c: [self.skus[n] for n in np.argsort(-(products @ np.array(v)))[:limit]] for c, v in self.customer_vectors(weights, customers).items()}
