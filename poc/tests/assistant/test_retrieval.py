from sanad.assistant.domain.models import Chunk
from sanad.assistant.domain.ranking import bm25, rrf


def chunk(name, text):
    return Chunk(name, text, "en", "2026-01-01", "9999-12-31")


CHUNKS = [chunk("A", "headphones can be returned within 14 days"), chunk("B", "opened food can not be returned"), chunk("C", "charger SKU-4471 can be returned")]


def test_bm25_finds_an_exact_code():
    assert bm25("return SKU-4471", CHUNKS)[0] == "C"


def test_bm25_misses_a_synonym():
    assert bm25("earbuds", CHUNKS) == []


def test_rrf_rewards_agreement():
    assert rrf([["A", "C", "B"], ["C", "B", "A"]]) == ["C", "A", "B"]


def test_rrf_keeps_a_chunk_found_by_one_search():
    assert "D" in rrf([["A", "D"], ["A"]])
