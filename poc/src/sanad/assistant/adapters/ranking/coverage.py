"""Re-ranking without a model."""
from ....shared.text import meanings
from ...domain.models import Chunk
from ...domain.ports import Reranker
from ...domain.ranking import idf


CITIES = set(meanings("Riyadh Jeddah Dammam Khobar Makkah Madinah الرياض جدة الدمام الخبر مكة المدينة"))
UNKNOWN, CITY = 0.3, 0.1
FULL = 0.9                       # covering this much of the question is a full match


class CoverageReranker(Reranker):
    """How much of the question does this clause cover? Rare words count more."""
    name = "word coverage"
    minimum = 0.5

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]:
        vocabulary = [set(meanings(c.text)) for c in corpus]
        weights = {}
        for word in set(meanings(question)):
            found_in = sum(word in v for v in vocabulary)
            # An unknown word tells us little, and a city alone is not a topic.
            weights[word] = CITY if word in CITIES else idf(found_in, len(vocabulary)) if found_in else UNKNOWN
        total = sum(weights.values()) or 1.0
        covered = [sum(w for word, w in weights.items() if word in set(meanings(c.text))) / total for c in chunks]
        return [min(share / FULL, 1.0) for share in covered]
