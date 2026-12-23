import pytest

from sanad.assistant.adapters.ranking.coverage import CoverageReranker
from sanad.assistant.adapters.ranking.cross_encoder import CrossEncoderReranker
from sanad.assistant.adapters.vector.qdrant_index import QdrantIndex
from sanad.assistant.domain.models import Chunk
from sanad.assistant.services.retrieval_service import RetrievalService
from sanad.shared.llm.offline import HashEmbedder


class FakeEncoder:
    """Stands in for the downloaded model: raw scores, which can be any number."""

    def __init__(self, *logits):
        self.logits, self.seen = logits, []

    def rerank(self, question, texts):
        self.seen = list(texts)
        return iter(self.logits[: len(self.seen)])


def chunk(n):
    return Chunk(f"d#{n}", f"Delivery {n}\ndelivery takes {n} days", "en", "2026-01-01", "9999-12-31")


def test_raw_scores_become_zero_to_one():
    scores = CrossEncoderReranker("m", CoverageReranker(), encoder=FakeEncoder(8.0, 0.0, -8.0)).score("q", [chunk(n) for n in range(3)], [])
    assert scores == pytest.approx([1, 0.5, 0], abs=0.001)


def test_only_the_best_candidates_are_read():
    encoder = FakeEncoder(1.0, 1.0)
    assert CrossEncoderReranker("m", CoverageReranker(), limit=2, encoder=encoder).score("q", [chunk(n) for n in range(5)], [])[2:] == [0.0] * 3
    assert len(encoder.seen) == 2


@pytest.mark.parametrize("logits,expected", [((-5.0, 5.0), 1), ((-5.0, -5.0), 0)])
def test_the_cross_encoder_decides_the_order_and_what_is_dropped(logits, expected):
    embedder, index, chunks = HashEmbedder(), QdrantIndex(), [chunk(1), chunk(2)]
    index.go_live(index.build(chunks, embedder.embed_documents([c.text for c in chunks]), embedder.name))
    found = RetrievalService(embedder, index, CrossEncoderReranker("m", CoverageReranker(), encoder=FakeEncoder(*logits)), 0.5).run("delivery", "en", "2026-12-23")
    assert len(found) == expected


def test_word_coverage_works_without_a_model():
    chunks = [Chunk(n, t, "en", "2026-01-01", "9999-12-31") for n, t in [("A", "headphones 7 days"), ("B", "food")]]
    scores = CoverageReranker().score("headphones", chunks, chunks)
    assert scores[0] >= 0.5 > scores[1]


def test_a_broken_cross_encoder_falls_back():
    class Broken:
        def rerank(self, question, texts):
            raise RuntimeError("no model file")

    chunks = [chunk(1), chunk(2)]
    assert CrossEncoderReranker("m", CoverageReranker(), encoder=Broken()).score("delivery", chunks, chunks) == CoverageReranker().score("delivery", chunks, chunks)
