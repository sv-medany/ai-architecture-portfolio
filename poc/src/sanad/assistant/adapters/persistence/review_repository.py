from datetime import UTC, datetime, timedelta

from ....shared.dates import today_in_riyadh
from ....shared.persistence.database import Database
from ...domain.models import Cause, FoundBy, GoldenCase, GradedTurn, Review
from ...domain.repositories import FeedbackRepository, GradeRepository, ReviewRepository


class SqlFeedbackRepository(FeedbackRepository):
    def __init__(self, database: Database):
        self.database = database

    def rate(self, turn: int, customer_id: str, helpful: bool) -> bool:
        with self.database.transaction() as now:
            if not now.read("SELECT 1 FROM turn WHERE id = ? AND customer_id = ?", turn, customer_id):
                return False
            now.write("INSERT INTO feedback (turn_id, helpful) VALUES (?, ?) ON CONFLICT (turn_id) DO UPDATE SET helpful = excluded.helpful", turn, helpful)
            return True


class SqlReviewRepository(ReviewRepository):
    def __init__(self, database: Database):
        self.database = database

    def open(self, turn: int, found_by: FoundBy, detail: str) -> None:
        self.database.write("INSERT INTO review (turn_id, found_by, detail) VALUES (?, ?, ?) ON CONFLICT DO NOTHING", turn, found_by.value, detail)

    def waiting(self, limit: int) -> list[Review]:
        rows = self.database.read("""SELECT t.id, t.question, t.answer, t.evidence, r.found_by, r.detail
                                     FROM review r JOIN turn t ON t.id = r.turn_id WHERE r.cause IS NULL ORDER BY t.id DESC LIMIT ?""", limit)
        return [Review(*row) for row in rows]

    def close(self, turn: int, cause: Cause, editor_id: str) -> bool:
        return bool(self.database.read("UPDATE review SET cause = ?, editor_id = ?, closed_at = CURRENT_TIMESTAMP WHERE turn_id = ? AND cause IS NULL RETURNING turn_id", cause.value, editor_id, turn))

    def as_case(self, turn: int, source: str, must_say: str) -> GoldenCase | None:
        found = self.database.read("SELECT customer_id, conversation_id, CAST(created_at AS TEXT) FROM turn WHERE id = ?", turn)
        if not found:
            return None
        customer, conversation, at = found[0]
        questions = self.database.read("SELECT question FROM turn WHERE customer_id = ? AND conversation_id = ? AND id <= ? ORDER BY id DESC LIMIT 4", customer, conversation, turn)
        when = datetime.fromisoformat(at)
        day = today_in_riyadh(when if when.tzinfo else when.replace(tzinfo=UTC))
        return GoldenCase(f"from a real chat, {turn}", [question for (question,) in reversed(questions)], customer, day, source, must_say)


class SqlGradeRepository(GradeRepository):
    def __init__(self, database: Database):
        self.database = database

    def not_graded(self, hours: int) -> list[GradedTurn]:
        rows = self.database.read("""SELECT t.id, t.question, t.evidence, t.answer FROM turn t LEFT JOIN judge_score s ON s.turn_id = t.id
                                     WHERE s.turn_id IS NULL AND t.evidence <> '' AND t.created_at >= ? ORDER BY t.id""", _before_now(timedelta(hours=hours)))
        return [GradedTurn(*row) for row in rows]

    def add(self, turn: int, supported: bool, correct: bool, reason: str, judge: str) -> None:
        self.database.write("INSERT INTO judge_score (turn_id, supported, correct, reason, judge) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING", turn, supported, correct, reason, judge)

    def supported_share(self, days: int) -> tuple[float, int]:
        rows = self.database.read("SELECT supported FROM judge_score WHERE at >= ?", _before_now(timedelta(days=days)))
        return (sum(bool(supported) for (supported,) in rows) / len(rows) if rows else 1.0), len(rows)


def _before_now(time: timedelta) -> str:
    return (datetime.now(UTC) - time).strftime("%Y-%m-%d %H:%M:%S+00")
