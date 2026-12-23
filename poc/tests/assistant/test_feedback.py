"""A bad answer goes to a person, and then into the tests."""
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from sanad.assistant.adapters.golden_folder import GoldenFolder
from sanad.assistant.adapters.persistence.policy_editor_repository import SqlPolicyEditorRepository, seed_editors
from sanad.assistant.adapters.persistence.review_repository import SqlFeedbackRepository, SqlReviewRepository
from sanad.assistant.adapters.persistence.turn_repository import SqlTurnRepository
from sanad.assistant.api.app import create_app
from sanad.assistant.bootstrap import MIGRATIONS
from sanad.assistant.domain.models import Cause, Turn
from sanad.assistant.services.feedback_service import FeedbackService, NotReviewed
from sanad.shared.config import Settings
from sanad.shared.persistence.database import Database


@pytest.fixture()
def store(database_url, tmp_path):
    database = Database(database_url, MIGRATIONS)
    seed_editors(database, "secret")
    service = FeedbackService(SqlFeedbackRepository(database), SqlReviewRepository(database), GoldenFolder(tmp_path / "golden"))
    yield SqlTurnRepository(database), service, SqlPolicyEditorRepository(database).by_id("e1"), tmp_path / "golden"
    database.close()


def test_a_reviewed_mistake_becomes_a_test(store):
    turns, service, mona, golden = store
    turns.add("chat", "c1", Turn("Can I return headphones?", "Yes [returns-en-v2#3]", "[returns-en-v2#3] ..."))
    turn = turns.add("chat", "c1", Turn("and if I opened them?", "Yes [returns-en-v2#3]", "[returns-en-v2#3] ..."))
    assert service.rate(turn, "c1", helpful=False) and service.rate(turn, "c1", helpful=False)
    assert [(r.turn, r.found_by) for r in service.waiting()] == [(turn, "customer")]
    assert service.close(turn, Cause.LEFT_OUT, "returns-en-v2#3", "seal", mona) and service.waiting() == []
    case = json.loads(next(golden.glob("*.json")).read_text(encoding="utf-8"))
    assert case["messages"] == ["Can I return headphones?", "and if I opened them?"] and case["must_say"] == "seal" and len(case["today"]) == 10
    with pytest.raises(NotReviewed):
        service.close(turn, Cause.LEFT_OUT, "returns-en-v2#3", "", mona)


def test_a_customer_can_only_rate_their_own_answers(store):
    turns, service, _, _ = store
    turn = turns.add("chat", "c1", Turn("q", "a", "e"))
    assert not service.rate(turn, "c2", helpful=False) and not service.rate(999, "c1", helpful=False) and service.waiting() == []


def test_a_good_rating_needs_no_review(store):
    turns, service, _, _ = store
    assert service.rate(turns.add("chat", "c1", Turn("q", "a", "e")), "c1", helpful=True) and service.waiting() == []


def test_some_causes_make_no_test_and_others_need_the_right_clause(store):
    turns, service, mona, golden = store
    first, second = (turns.add("chat", "c1", Turn("q", "a", "e")) for _ in range(2))
    service.rate(first, "c1", helpful=False)
    service.rate(second, "c1", helpful=False)
    assert service.close(first, Cause.ANSWER_WAS_FINE, "", "", mona) is False and not golden.exists()
    for wrong in ("", "../../etc/passwd", "returns"):
        with pytest.raises(NotReviewed):
            service.close(second, Cause.WRONG_CLAUSE, wrong, "", mona)
    assert len(service.waiting()) == 1


def test_deleting_a_customer_deletes_their_ratings_and_reviews(store):
    turns, service, _, _ = store
    service.rate(turns.add("chat", "c1", Turn("q", "a", "e")), "c1", helpful=False)
    turns.delete_customer("c1")
    assert service.waiting() == []


@pytest.fixture()
def client(tmp_path):
    source = Settings().policies
    shutil.copytree(source, tmp_path / "policies")
    shutil.copy(source.parent / "index_checks.json", tmp_path)
    return TestClient(create_app(Settings(mode="offline", policies=tmp_path / "policies")))


def test_from_thumbs_down_to_test_through_the_api(client, tmp_path):
    customer = {"x-token": client.get("/demo-token/customer/c1").json()["token"]}
    turn = client.post("/chat", json={"message": "Can I return headphones?"}, headers=customer).json()["turn"]
    assert client.post("/chat/feedback", json={"turn": turn, "helpful": False}).status_code == 422               # not signed in
    assert client.post("/chat/feedback", json={"turn": turn, "helpful": False}, headers=customer).status_code == 204
    assert client.get("/desk/reviews").status_code == client.post(f"/desk/reviews/{turn}", json={"cause": Cause.LEFT_OUT}).status_code == 401
    client.post("/desk/login", json={"username": "mona", "password": Settings().demo_password})
    review = client.get("/desk/reviews").json()["waiting"][0]
    assert review["turn"] == turn and "seal is broken" in review["evidence"]
    assert client.post(f"/desk/reviews/{turn}", json={"cause": Cause.LEFT_OUT, "source": "no clause"}).status_code == 422
    assert client.post(f"/desk/reviews/{turn}", json={"cause": Cause.LEFT_OUT, "source": "returns-en-v2#3", "must_say": "seal"}).json() == {"became_a_test": True}
    assert len(list((tmp_path / "golden").glob("*.json"))) == 1 and client.get("/desk/reviews").json()["waiting"] == []
