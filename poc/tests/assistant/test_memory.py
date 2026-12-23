import pytest

from sanad.assistant.adapters.persistence.conversation_repository import SqlConversationRepository
from sanad.assistant.adapters.persistence.turn_repository import SqlTurnRepository
from sanad.assistant.services.memory_service import MemoryService
from sanad.assistant.bootstrap import MIGRATIONS
from sanad.assistant.domain.models import Memory, PinnedFacts, Turn
from sanad.shared.persistence.database import Database


@pytest.fixture()
def memory(database_url):
    database = Database(database_url, MIGRATIONS)
    return MemoryService(SqlConversationRepository(database), SqlTurnRepository(database), recent=2)


def fill(memory, turns=5):
    for n in range(turns):
        memory.remember("chat", "c1", Turn(f"question {n}", "answer"), PinnedFacts(order_id="1042"))


def test_old_turns_are_summarized_and_recent_ones_kept(memory):
    fill(memory)
    recalled = memory.recall("chat", "c1")
    assert [t.question for t in recalled.recent] == ["question 3", "question 4"]
    assert "question 0" in recalled.summary and "question 3" not in recalled.summary
    assert recalled.pinned == PinnedFacts(order_id="1042")


def test_customers_never_share_a_conversation(memory):
    fill(memory)
    assert memory.recall("chat", "c2") == Memory()


def test_deletion_removes_everything(memory):
    fill(memory)
    memory.forget("c1")
    assert memory.recall("chat", "c1") == Memory()
