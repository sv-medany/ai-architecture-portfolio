"""The nightly judge reads some of the real answers and never grades when it can't be trusted."""
import json
import random

import pytest

from sanad.assistant.adapters.persistence.review_repository import SqlGradeRepository, SqlReviewRepository
from sanad.assistant.adapters.persistence.turn_repository import SqlTurnRepository
from sanad.assistant.bootstrap import MIGRATIONS, build_services, with_policies
from sanad.assistant.domain.models import ChatContext, Turn
from sanad.campaigns.bootstrap import build_campaigns
from sanad.quality import nightly
from sanad.quality.adapters.judge_cases import labelled_answers
from sanad.quality.bootstrap import EVALS
from sanad.quality.services.evaluation_service import EvaluationService
from sanad.quality.services.judge_service import JudgeService
from sanad.quality.services.nightly_service import NightlyGrading, QualityAlarm
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.persistence.database import Database


class SeesBadAnswers:
    """Says no to every answer with the word BAD in it."""
    name = "judge"

    def complete(self, system, user, schema=None):
        good = "BAD" not in user
        return json.dumps({"reason": "left out the seal rule" if not good else "fine", "supported": good, "correct": good})


@pytest.fixture()
def night(database_url):
    database = Database(database_url, MIGRATIONS)
    turns, reviews = SqlTurnRepository(database), SqlReviewRepository(database)
    yield turns, reviews, NightlyGrading(JudgeService(LLMGateway([SeesBadAnswers()]), "test judge"), labelled_answers(EVALS / "judge_cases.json"), SqlGradeRepository(database), reviews, random.Random(1))
    database.close()


def test_five_percent_is_read_and_nothing_twice(night):
    turns, _, grading = night
    for n in range(40):
        turns.add("chat", "c1", Turn(f"q{n}", "good", "evidence"))
    turns.add("chat", "c1", Turn("hello", "Hello, I'm Sanad"))                    # a fixed reply has nothing to check
    assert grading.grade(0.05) == "read 2 of 40 answers, 0 sent to a person"
    assert grading.grade(1.0) == "read 38 of 38 answers, 0 sent to a person"
    assert grading.weekly_alarm() == "100% of 40 graded answers were supported this week"


def test_a_low_score_goes_to_a_person_and_raises_the_alarm(night):
    turns, reviews, grading = night
    turns.add("chat", "c1", Turn("q", "BAD", "evidence"))
    turns.add("chat", "c1", Turn("q", "good", "evidence"))
    assert grading.grade(1.0) == "read 2 of 2 answers, 1 sent to a person"
    assert [(r.answer, r.found_by, r.detail) for r in reviews.waiting(5)] == [("BAD", "judge", "left out the seal rule")]
    with pytest.raises(QualityAlarm, match="50%"):
        grading.weekly_alarm()


def test_a_judge_that_disagrees_with_people_stops_the_night(night):
    with pytest.raises(QualityAlarm, match="doesn't agree"):
        night[2].check_judge()


def test_a_quiet_day_is_fine(night):
    assert night[2].grade(0.05) == "read 0 of 0 answers, 0 sent to a person" and "0 graded" in night[2].weekly_alarm()


@pytest.mark.parametrize("must_say, passes", [("seal", True), ("a word it never says", False)])
def test_the_release_gate_asks_the_questions_from_real_chats(tmp_path, must_say, passes):
    case = {"name": "from a real chat, 7", "messages": ["Can I return headphones?"], "customer": "c2", "today": "2026-12-23", "source": "returns-en-v2#3", "must_say": must_say}
    (tmp_path / "7.json").write_text(json.dumps(case), encoding="utf-8")
    settings = Settings(mode="offline")
    evaluation = EvaluationService(with_policies(build_services(settings), settings), build_campaigns(settings), EVALS, golden=tmp_path)
    found = [r.passed for r in evaluation.run() if r.name == "from a real chat, 7" and r.stage == "answers"]
    assert found == [passes]


def test_the_whole_night_runs_offline(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SANAD_MODE", "offline")
    monkeypatch.setenv("SANAD_ASSISTANT_DATABASE", str(tmp_path / "chats.db"))
    settings = Settings()
    with_policies(build_services(settings), settings).assistant.chat("Can I return headphones?", ChatContext("c1", "night", "2026-12-23"))
    for step in (["check"], ["grade", "1.0"], ["alarm"]):
        monkeypatch.setattr("sys.argv", ["nightly", *step])
        assert nightly.main() == 0
    assert "read 1 of 1 answers, 0 sent to a person" in capsys.readouterr().out
