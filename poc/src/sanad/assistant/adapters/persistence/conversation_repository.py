from ....shared.persistence.database import Database
from ...domain.models import ConversationState, PinnedFacts
from ...domain.repositories import ConversationRepository


class SqlConversationRepository(ConversationRepository):
    def __init__(self, database: Database):
        self.database = database

    def get(self, conversation: str, customer_id: str) -> ConversationState:
        rows = self.database.read("SELECT order_id, product, summary FROM conversation WHERE customer_id = ? AND id = ?", customer_id, conversation)
        return ConversationState(PinnedFacts(*rows[0][:2]), rows[0][2]) if rows else ConversationState()

    def save(self, conversation: str, customer_id: str, state: ConversationState) -> None:
        self.database.write(
            """INSERT INTO conversation (customer_id, id, order_id, product, summary) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT (customer_id, id) DO UPDATE SET order_id = excluded.order_id, product = excluded.product,
                                                           summary = excluded.summary, updated_at = CURRENT_TIMESTAMP""",
            customer_id, conversation, state.pinned.order_id, state.pinned.product, state.summary)

    def delete_customer(self, customer_id: str) -> None:
        self.database.write("DELETE FROM conversation WHERE customer_id = ?", customer_id)
