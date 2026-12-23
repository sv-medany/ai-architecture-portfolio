"""Online path: one chat turn, from message to checked answer."""
import time
from collections.abc import Iterator
from contextlib import contextmanager

from ...shared.dates import hide_dates
from ...shared.llm.gateway import LLMGateway
from ...shared.llm.ports import ModelUnavailable
from ...shared.security.guards import input_guard
from ...shared.text import is_arabic
from ..domain.deadlines import Deadline, deadlines
from ..domain.models import ChatContext, Chunk, Memory, Order, Reply, Trace, Turn
from ..domain.output_guard import output_guard
from ..domain.ports import IndexUnavailable, OrderReader
from ..domain.routing import claims_purchase, find_order_number, find_product, rewrite
from .intent_router import OUT_OF_SCOPE, UNCLEAR, IntentRouter
from .memory_service import MemoryService
from .messages import ARABIC, FIXED, LAST_DAY, SYSTEM, TODAYS_POLICY
from .retrieval_service import RetrievalService


class AssistantService:
    def __init__(self, router: IntentRouter, retrieve: RetrievalService, orders: OrderReader, memory: MemoryService, gateway: LLMGateway, seconds: float = 0):
        self.router, self.retrieve, self.orders, self.memory, self.gateway, self.seconds = router, retrieve, orders, memory, gateway, seconds

    def chat(self, message: str, context: ChatContext) -> Reply:
        started = time.perf_counter()
        arabic = is_arabic(message)
        checked = input_guard(message)
        memory = self.memory.recall(context.conversation, context.customer_id)
        trace = Trace(question=checked.text)
        try:
            answer = self._answer(checked.text, arabic, memory, context, trace, started) if checked.safe else FIXED["blocked"][arabic]
        except IndexUnavailable:                               # orders and small talk still work without the index
            trace.problems, answer = ["the policy index is not answering"], FIXED["human"][arabic]
        turn = self.memory.remember(context.conversation, context.customer_id, Turn(checked.text, answer, trace.evidence), memory.pinned)
        trace.ms = round((time.perf_counter() - started) * 1000)
        return Reply(answer, trace, turn)

    def _answer(self, text: str, arabic: bool, memory: Memory, context: ChatContext, trace: Trace, started: float) -> str:
        pinned = memory.pinned
        text = finish_earlier_question(text, memory)
        pinned.product = find_product(text) or pinned.product          # a new value replaces the old one
        pinned.order_id = find_order_number(text) or pinned.order_id
        with timed(trace, "route"):
            intent = self.router.choose(text, memory)
        roads = intent.roads
        trace.roads, trace.confidence, trace.decided_by = sorted(roads), intent.confidence, intent.decided_by
        if "small_talk" in roads:
            return FIXED["hello"][arabic]
        if UNCLEAR in roads:
            return FIXED["unclear"][arabic]
        if OUT_OF_SCOPE in roads:
            return FIXED["out_of_scope"][arabic]

        order = None
        if "order" in roads:
            if pinned.order_id is None:
                return FIXED["need_order" if claims_purchase(text) else "which"][arabic]
            with timed(trace, "order"):
                order = self.orders.get_order(pinned.order_id, context.customer_id)
            if order is None:
                pinned.order_id = None
                return FIXED["no_order"][arabic]
            pinned.product = ARABIC[order.item] if arabic else order.item

        chunks: list[Chunk] = []
        if "policy" in roads:
            trace.policy_date = order.bought if order else context.today      # the policy in force when they bought it
            trace.query = rewrite(text, pinned)
            chunks = self._search(arabic, trace)
            follows_up = pinned.product and not find_product(text)
            if not chunks and (order or follows_up):            # the wording hid the point, so ask about the product itself
                trace.query = f"إرجاع {pinned.product}" if arabic else f"return {order.item if order else pinned.product}"
                chunks = self._search(arabic, trace)
            if not chunks:
                return FIXED["unknown"][arabic]
        trace.sources, trace.scores = [c.id for c in chunks], [c.score for c in chunks]
        return self._write(text, arabic, memory, order, chunks, context, trace, started)

    def _search(self, arabic: bool, trace: Trace) -> list[Chunk]:
        with timed(trace, "search"):
            return self.retrieve.run(trace.query, "ar" if arabic else "en", trace.policy_date)

    def _write(self, text: str, arabic: bool, memory: Memory, order: Order | None, chunks: list[Chunk], context: ChatContext, trace: Trace, started: float) -> str:
        facts = order_facts(order, arabic) if order else ""
        limits = deadlines(chunks, order.bought, context.today) if order else []
        trace.deadlines = [f"{d.clause}: {d.last_day}" for d in limits]
        known = "\n".join([facts, *(f"[{d.clause}] {last_day(d, arabic)}" for d in limits)])
        trace.evidence = "\n".join([known, *(f"[{c.id}] {c.text}" for c in chunks)]).strip()
        note = "" if order else " " + TODAYS_POLICY[arabic]
        prompt = build_prompt(text, known, chunks, memory)
        for attempt in range(2):                               # one retry, then the policy text itself
            if attempt and not self._time_for_another(started, trace.steps["write"]):
                break
            try:
                with timed(trace, "write"):
                    draft = self.gateway.complete(SYSTEM, prompt + rejected(trace.problems))
            except ModelUnavailable:
                trace.model = "none: showing the policy text"
                return excerpt(facts, chunks, limits, arabic) + note
            trace.model, trace.problems = draft.host, output_guard(draft.text, chunks, known)
            if not trace.problems:
                return draft.text + note
        trace.model = "drafts rejected: showing the policy text"
        return f"{excerpt(facts, chunks, limits, arabic)}{note} {FIXED['offer'][arabic]}"

    def _time_for_another(self, started: float, last_ms: int) -> bool:
        """A second draft takes about as long as the first. Too late? The policy text is instant and always right."""
        return not self.seconds or time.perf_counter() - started + last_ms / 1000 <= self.seconds


@contextmanager
def timed(trace: Trace, step: str) -> Iterator[None]:
    started = time.perf_counter()
    try:
        yield
    finally:
        trace.steps[step] = trace.steps.get(step, 0) + round((time.perf_counter() - started) * 1000)


def rejected(problems: list[str]) -> str:
    return f"\n\nYOUR LAST DRAFT WAS REJECTED: it {'; it '.join(problems)}. Write it again without that problem." if problems else ""


def finish_earlier_question(text: str, memory: Memory) -> str:
    """We asked for an order number and got one, so go back to the question that needed it."""
    waiting = memory.recent and memory.recent[-1].answer in FIXED["need_order"]
    return f"{memory.recent[-1].question} {text}" if waiting and find_order_number(text) else text


def order_facts(order: Order, arabic: bool) -> str:
    if arabic:
        return f"الطلب {order.id}: {ARABIC[order.item]}، الحالة: {ARABIC[order.status]}، تاريخ الشراء: {order.bought}."
    return f"Order {order.id} ({order.item}) is {order.status}. You bought it on {order.bought}."


def last_day(deadline: Deadline, arabic: bool) -> str:
    return LAST_DAY[deadline.is_open][arabic].format(deadline.last_day)


def build_prompt(text: str, known: str, chunks: list[Chunk], memory: Memory) -> str:
    """The customer's own dates are hidden, so the model can only use ours."""
    sources = "\n".join(f"[{c.id}] {c.text}" for c in chunks)
    recent = "\n".join(f"Customer: {hide_dates(t.question)}\nSanad: {t.answer}" for t in memory.recent)
    parts = {"SOURCES": sources, "ORDER and DEADLINES": known.strip() or "No order was named, so don't write any date.", "EARLIER": hide_dates(memory.summary), "RECENT TURNS": recent, "QUESTION": hide_dates(text)}
    return "\n\n".join(f"{name}:\n{value}" for name, value in parts.items() if value)


def excerpt(facts: str, chunks: list[Chunk], limits: list[Deadline], arabic: bool) -> str:
    """No model, or no draft we can trust: show the facts and the best matching clauses as they are written."""
    by_clause = {d.clause: last_day(d, arabic) for d in limits}
    close = [c for c in chunks if c.score >= 0.85 * chunks[0].score][:2]
    return " ".join(part for part in [facts, *(f"{c.body} [{c.id}] {by_clause.get(c.id, '')}".strip() for c in close)] if part)
