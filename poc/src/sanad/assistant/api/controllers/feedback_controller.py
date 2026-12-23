from fastapi import HTTPException

from ...domain.models import PolicyEditor
from ...services.feedback_service import FeedbackService, NotReviewed
from ..schemas import Rating, ReviewDecision, ReviewResult, ReviewsView, ReviewView


class FeedbackController:
    def __init__(self, feedback: FeedbackService):
        self.feedback = feedback

    def rate(self, rating: Rating, customer_id: str) -> None:
        if not self.feedback.rate(rating.turn, customer_id, rating.helpful):
            raise HTTPException(404, "I can't find that answer")

    def waiting(self) -> ReviewsView:
        return ReviewsView(waiting=[ReviewView.model_validate(review) for review in self.feedback.waiting()])

    def close(self, turn: int, decision: ReviewDecision, editor: PolicyEditor) -> ReviewResult:
        try:
            return ReviewResult(became_a_test=self.feedback.close(turn, decision.cause, decision.source.strip(), decision.must_say, editor))
        except NotReviewed as reason:
            raise HTTPException(422, str(reason)) from reason
