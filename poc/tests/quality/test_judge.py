"""The judge helps only when it agrees with people, and it never sees who wrote an answer."""
import json
from dataclasses import replace

import pytest

from sanad.assistant.bootstrap import build_services, with_policies
from sanad.campaigns.bootstrap import build_campaigns
from sanad.quality.adapters.judge_cases import labelled_answers
from sanad.quality.bootstrap import EVALS, build_judge
from sanad.quality.domain.gate import MINIMUM, reasons_to_block
from sanad.quality.domain.judging import Verdict, agreement, kappa
from sanad.quality.domain.models import Scores
from sanad.quality.services.evaluation_service import EvaluationService
from sanad.quality.services.judge_service import JudgeService
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.ports import ModelUnavailable

LABELLED = labelled_answers(EVALS / "judge_cases.json")


class Judge:
    """Knows people's labels. A careless one says yes to everything."""
    name = "judge"

    def __init__(self, careless=False):
        self.careless, self.seen = careless, []

    def complete(self, system, user, schema=None):
        self.seen.append(user)
        label = next((item.label for item in LABELLED if item.case.answer in user and item.case.question in user), Verdict(True, True))
        return json.dumps({"reason": "because", "supported": self.careless or label.supported, "correct": self.careless or label.correct})


def evaluate(model):
    settings = Settings(mode="offline")
    evaluation = EvaluationService(with_policies(build_services(settings), settings), build_campaigns(settings), EVALS, JudgeService(LLMGateway([model])), LABELLED)
    return evaluation, evaluation.scores(list(evaluation.run()))


def test_kappa_ignores_luck():
    assert kappa([True, False], [True, False]) == 1
    assert kappa([True, True, False, False], [True, False, True, False]) == 0
    assert kappa([True] * 9 + [False], [True] * 10) == 0                 # 90% the same, but it only ever says yes


def test_the_labels_are_balanced_in_both_languages():
    for language in ("ar", "en"):
        labels = [item.label for item in LABELLED if item.case.language == language]
        assert len(labels) == 15 and 5 <= sum(label.supported for label in labels) <= 10 and 5 <= sum(label.correct for label in labels) <= 10


def test_agreement_is_measured_per_language():
    english_only = [item.label if item.case.language == "en" else Verdict(True, True) for item in LABELLED]
    found = {(a.language, a.question): a for a in agreement(LABELLED, english_only)}
    assert found["en", "supported"].good_enough and not found["ar", "supported"].good_enough


def test_a_judge_that_agrees_with_people_scores_the_answers():
    model = Judge()
    evaluation, scores = evaluate(model)
    assert scores.stages["supported (judge)"] == scores.stages["correct (judge)"] == 1 and len(evaluation.answered) >= 10
    assert not any(word in text for text in model.seen for word in ("qwen", "version_id", "offline-hash"))


def test_a_careless_judge_is_left_out():
    evaluation, scores = evaluate(Judge(careless=True))
    assert not any("judge" in stage for stage in scores.stages) and evaluation.agreements


def test_a_low_judge_score_blocks_the_release():
    good = Scores({stage: 1.0 for stage in MINIMUM}, 900)
    low = replace(good, stages={**good.stages, "supported (judge)": 0.94, "correct (judge)": 0.9})
    assert reasons_to_block(low, "models", None) == ["supported (judge) is 94%, needs 95%"]


def test_an_unreadable_verdict_is_an_error_not_a_pass():
    class Broken(Judge):
        def complete(self, system, user, schema=None):
            return "looks fine to me"

    with pytest.raises(ModelUnavailable):
        JudgeService(LLMGateway([Broken()])).judge(LABELLED[0].case)


def test_offline_word_rules_stand_in_and_must_agree_with_people_too():
    judge = build_judge(Settings(mode="offline"))
    assert judge.name == "word rules" and all(found.good_enough for found in judge.check_against_people(LABELLED))
    assert build_judge(Settings(mode="ollama")).name == Settings().judge_model and build_judge(Settings(mode="ollama", judge_model="")) is None
