"""Every night the judge reads a share of the day's real answers. Low scores go to a person."""
import math
import random

from ...assistant.domain.models import FoundBy
from ...assistant.domain.repositories import GradeRepository, ReviewRepository
from ...shared.text import is_arabic
from ..domain.judging import Answered, Labelled
from .judge_service import Judge

WEEKLY_MINIMUM = 0.95


class QualityAlarm(Exception):
    """Someone has to look at this. Airflow shows the step in red."""


class NightlyGrading:
    def __init__(self, judge: Judge, labelled: list[Labelled], grades: GradeRepository, reviews: ReviewRepository, luck: random.Random | None = None):
        self.judge, self.labelled, self.grades, self.reviews, self.luck = judge, labelled, grades, reviews, luck or random.Random()

    def check_judge(self) -> str:
        found = self.judge.check_against_people(self.labelled)
        summary = ", ".join(f"{a.language} {a.question} {a.kappa:.2f}" for a in found)
        if not all(a.good_enough for a in found):
            raise QualityAlarm(f"the judge doesn't agree with people enough, so nothing is graded tonight: {summary}")
        return f"{self.judge.name}, agreement with people: {summary}"

    def grade(self, share: float) -> str:
        """Picks at random, so nobody can tell which answers will be read."""
        answers = self.grades.not_graded(hours=24)
        chosen = self.luck.sample(answers, min(len(answers), math.ceil(len(answers) * share)))
        low = 0
        for turn in chosen:
            verdict = self.judge.judge(Answered(str(turn.id), turn.question, turn.evidence, turn.answer, "ar" if is_arabic(turn.answer) else "en"))
            self.grades.add(turn.id, verdict.supported, verdict.correct, verdict.reason, self.judge.name)
            if not (verdict.supported and verdict.correct):
                low += 1
                self.reviews.open(turn.id, FoundBy.JUDGE, verdict.reason)
        return f"read {len(chosen)} of {len(answers)} answers, {low} sent to a person"

    def weekly_alarm(self) -> str:
        share, graded = self.grades.supported_share(days=7)
        if share < WEEKLY_MINIMUM:
            raise QualityAlarm(f"only {share:.0%} of {graded} graded answers were supported this week, needs {WEEKLY_MINIMUM:.0%}")
        return f"{share:.0%} of {graded} graded answers were supported this week"
