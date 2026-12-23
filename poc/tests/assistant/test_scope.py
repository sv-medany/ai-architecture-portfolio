"""Questions outside the store never reach the policy search, and weak matches are never used."""
import json

import pytest

from sanad.assistant.adapters.ranking.coverage import CoverageReranker
from sanad.assistant.adapters.vector.qdrant_index import QdrantIndex
from sanad.assistant.services.messages import FIXED
from sanad.assistant.bootstrap import build_services, with_policies
from sanad.assistant.domain.models import ChatContext, Chunk, Memory, PinnedFacts, Turn
from sanad.assistant.services.intent_router import ModelRouter, RuleRouter
from sanad.assistant.services.retrieval_service import RetrievalService
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.offline import HashEmbedder

SETTINGS = Settings(mode="offline")


class Model:
    name = "model"

    def __init__(self, reply):
        self.reply, self.seen = reply, ""

    def complete(self, system, user, schema=None):
        self.seen = user
        return self.reply


def answer(*roads, confidence=9):
    return json.dumps({"roads": roads, "confidence": confidence})


def router(reply):
    return ModelRouter(LLMGateway([Model(reply)]), RuleRouter(), 0.6)


@pytest.mark.parametrize("question,roads", [
    ("Can I return headphones?", {"policy"}), ("How long does delivery take?", {"policy"}), ("كم مدة الضمان؟", {"policy"}), ("Where is order 1042?", {"order"}),
    ("Can I return order 1042?", {"order", "policy"}), ("hello", {"small_talk"}), ("Who won the match?", {"out_of_scope"})])
def test_rules_place_clear_questions(question, roads):
    assert RuleRouter().choose(question, Memory()).roads == roads


def test_the_model_reads_the_conversation_but_not_the_customers_dates():
    model = Model(answer("order", "policy"))
    memory = Memory(PinnedFacts("1044", "headphones"), "", [Turn("Where is order 1044?", "Delivered.")])
    intent = ModelRouter(LLMGateway([model]), RuleRouter(), 0.6).choose("it doesn't fit me, what now? I got it on 10 December", memory)
    assert intent.roads == {"order", "policy"} and intent.decided_by == "model"
    assert "Where is order 1044?" in model.seen and "headphones" in model.seen and "10 December" not in model.seen


def test_an_unsure_model_makes_sanad_ask_back():
    assert router(answer("order", confidence=4)).choose("the thing from before", Memory()).roads == {"unclear"}


@pytest.mark.parametrize("reply", ["nonsense", '{"roads": ["refund_now"], "confidence": 10}', answer("small_talk", "order"), '{"roads": 5}'])
def test_a_strange_reply_falls_back_to_rules(reply):
    intent = router(reply).choose("Can I return headphones?", Memory())
    assert intent.roads == {"policy"} and intent.decided_by == "rules"


def test_a_claimed_purchase_always_needs_the_order():
    assert router(answer("policy")).choose("I bought it on 10 December, can I return it?", Memory()).roads == {"order", "policy"}


def test_an_outside_question_never_reaches_the_search():
    assistant = with_policies(build_services(SETTINGS), SETTINGS).assistant

    class NoSearch:
        def run(self, *args):
            raise AssertionError("the search was called")

    assistant.retrieve = NoSearch()
    reply = assistant.chat("What is the weather in Riyadh?", ChatContext("c1", "x", "2026-12-23"))
    assert reply.answer == FIXED["out_of_scope"][0] and reply.trace.roads == ["out_of_scope"]


def retrieval(minimum, embedder=None):
    embedder, index = embedder or HashEmbedder(), QdrantIndex()
    chunks = [Chunk("d#1", "Delivery time\nRiyadh 2 working days", "en", "2026-01-01", "9999-12-31"), Chunk("d#2", "Warranty\nCovers faults", "en", "2026-01-01", "9999-12-31")]
    index.go_live(index.build(chunks, embedder.embed_documents([c.text for c in chunks]), embedder.name))
    return RetrievalService(embedder, index, CoverageReranker(), minimum)


def test_weak_matches_are_dropped_even_if_a_question_gets_this_far():
    service = retrieval(0.5)
    assert service.run("What is the weather in Riyadh?", "en", "2026-12-23") == []
    assert [c.id for c in service.run("How long is delivery to Riyadh?", "en", "2026-12-23")] == ["d#1"]
    assert all(c.score >= 0.5 for c in service.run("delivery time", "en", "2026-12-23"))
    assert retrieval(1.01).run("delivery time", "en", "2026-12-23") == []


def test_the_vector_search_has_its_own_minimum():
    embedder = HashEmbedder()
    index = retrieval(0).index
    question = embedder.embed_question("delivery time")
    everything = index.nearest(question, "en", "2026-12-23", embedder.name, 20)
    strong = index.nearest(question, "en", "2026-12-23", embedder.name, 20, minimum=0.3)
    assert len(everything) == 2 and [c.id for c in strong] == ["d#1"]


def test_the_checks_file_is_valid():
    assert all(set(c) == {"question", "language", "must_find"} for c in json.loads((SETTINGS.policies.parent / "index_checks.json").read_text(encoding="utf-8")))


@pytest.mark.parametrize("message,reply,roads", [
    ("Can I return headphones?", answer("order", "policy"), {"policy"}),                       # no order was mentioned
    ("I want to return order 1044", answer("order"), {"order", "policy"}),                     # needs the rule too
    ("Can SKU-4471 be returned?", answer("policy", confidence=3), {"policy"}),                 # unsure, but the rules agree
])
def test_code_corrects_common_slips_of_a_small_model(message, reply, roads):
    assert router(reply).choose(message, Memory()).roads == roads


def test_a_follow_up_with_odd_wording_still_finds_the_product_rule():
    assistant = with_policies(build_services(SETTINGS), SETTINGS).assistant
    context = ChatContext("c1", "follow", "2026-12-23")
    assistant.chat("Can I return headphones?", context)
    assert "returns-en-v2#3" in assistant.chat("and the policy if my cousin already wore them?", context).trace.sources
