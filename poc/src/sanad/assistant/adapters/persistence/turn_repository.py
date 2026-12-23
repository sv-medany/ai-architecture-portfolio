from ....shared.persistence.database import Database
from ...domain.models import Turn
from ...domain.repositories import TurnRepository


class SqlTurnRepository(TurnRepository):
    def __init__(self, database: Database):
        self.database = database

    def add(self, conversation: str, customer_id: str, turn: Turn) -> int:
        return self.database.read("INSERT INTO turn (customer_id, conversation_id, question, answer, evidence) VALUES (?, ?, ?, ?, ?) RETURNING id",
                                  customer_id, conversation, turn.question, turn.answer, turn.evidence)[0][0]

    def latest(self, conversation: str, customer_id: str, limit: int) -> list[Turn]:
        rows = self.database.read("SELECT question, answer FROM turn WHERE customer_id = ? AND conversation_id = ? ORDER BY id DESC LIMIT ?", customer_id, conversation, limit)
        return [Turn(*row) for row in reversed(rows)]

    def questions_before_latest(self, conversation: str, customer_id: str, limit: int) -> list[str]:
        rows = self.database.read("SELECT question FROM turn WHERE customer_id = ? AND conversation_id = ? ORDER BY id DESC LIMIT 100 OFFSET ?", customer_id, conversation, limit)
        return [question for (question,) in reversed(rows)]

    def delete_customer(self, customer_id: str) -> None:
        self.database.write("DELETE FROM turn WHERE customer_id = ?", customer_id)
