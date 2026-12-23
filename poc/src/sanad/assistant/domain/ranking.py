"""BM25 for exact words, and RRF to merge ranked lists."""
import math

from ...shared.text import words
from .models import Chunk


def idf(found_in: int, total: int) -> float:
    """Rare words are worth more."""
    return math.log(1 + (total - found_in + 0.5) / (found_in + 0.5))


def bm25(question: str, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> list[str]:
    documents = {c.id: words(c.text) for c in chunks}
    if not documents:
        return []
    average = sum(map(len, documents.values())) / len(documents)
    scores: dict[str, float] = {}
    for word in set(words(question)):
        found_in = sum(word in d for d in documents.values())
        for name, document in documents.items():
            repeats = document.count(word)
            if repeats:
                length = 1 - b + b * len(document) / average
                scores[name] = scores.get(name, 0) + idf(found_in, len(documents)) * repeats * (k1 + 1) / (repeats + k1 * length)
    return sorted(scores, key=lambda n: scores[n], reverse=True)


def rrf(rankings: list[list[str]], k: int = 60) -> list[str]:
    points: dict[str, float] = {}
    for ranking in rankings:
        for place, name in enumerate(ranking, start=1):
            points[name] = points.get(name, 0) + 1 / (k + place)
    return sorted(points, key=lambda n: points[n], reverse=True)
