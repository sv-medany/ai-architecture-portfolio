"""Bad answers go to a person, who names the cause. The question then joins the tests, so the mistake can't be released again."""
import re

from ..domain.models import Cause, FoundBy, PolicyEditor, Review
from ..domain.ports import GoldenSet
from ..domain.repositories import FeedbackRepository, ReviewRepository

CLAUSE = re.compile(r"[a-z]+(-[a-z]+)+-v\d+#\d+")


class NotReviewed(ValueError):
    """The review can't be saved. The message says why."""


class FeedbackService:
    def __init__(self, feedback: FeedbackRepository, reviews: ReviewRepository, golden: GoldenSet):
        self.feedback, self.reviews, self.golden = feedback, reviews, golden

    def rate(self, turn: int, customer_id: str, helpful: bool) -> bool:
        if not self.feedback.rate(turn, customer_id, helpful):
            return False
        if not helpful:
            self.reviews.open(turn, FoundBy.CUSTOMER, "The customer said this didn't help")
        return True

    def waiting(self) -> list[Review]:
        return self.reviews.waiting(20)

    def close(self, turn: int, cause: Cause, source: str, must_say: str, editor: PolicyEditor) -> bool:
        """Returns True when the question became a test."""
        becomes_a_test = cause not in (Cause.ANSWER_WAS_FINE, Cause.MISSING_POLICY)      # without a policy there is no right answer to test yet
        if becomes_a_test and not CLAUSE.fullmatch(source):
            raise NotReviewed("Name the clause that has the right answer, such as returns-en-v2#3")
        case = self.reviews.as_case(turn, source, must_say.strip()) if becomes_a_test else None
        if not self.reviews.close(turn, cause, editor.id):
            raise NotReviewed("This answer is not waiting for a review")
        if case:
            self.golden.add(case)
        return case is not None
