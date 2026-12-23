"""Hybrid compaction: store every turn, send little."""
from ..domain.models import ConversationState, Memory, PinnedFacts, Turn
from ..domain.repositories import ConversationRepository, TurnRepository


class MemoryService:
    def __init__(self, conversations: ConversationRepository, turns: TurnRepository, recent: int = 4, summary_limit: int = 1200):
        self.conversations, self.turns, self.recent, self.summary_limit = conversations, turns, recent, summary_limit

    def recall(self, conversation: str, customer_id: str) -> Memory:
        state = self.conversations.get(conversation, customer_id)
        return Memory(state.pinned, state.summary, self.turns.latest(conversation, customer_id, self.recent))

    def remember(self, conversation: str, customer_id: str, turn: Turn, pinned: PinnedFacts) -> int:
        turn_id = self.turns.add(conversation, customer_id, turn)
        older = self.turns.questions_before_latest(conversation, customer_id, self.recent)
        summary = "The customer asked earlier: " + "; ".join(older) if older else ""
        self.conversations.save(conversation, customer_id, ConversationState(pinned, summary[-self.summary_limit:]))
        return turn_id

    def forget(self, customer_id: str) -> None:
        """A deletion request removes turns, summaries and pinned facts."""
        self.turns.delete_customer(customer_id)
        self.conversations.delete_customer(customer_id)
