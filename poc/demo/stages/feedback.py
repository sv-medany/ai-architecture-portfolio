import json

from ..clients import AirflowClient, ReviewerClient
from .base import Stage

QUESTIONS = ["Can I return headphones?", "and if I opened them?"]


class FeedbackStage(Stage):
    name = "feedback"
    title = "7. A bad answer becomes a test"
    about = ("A customer says an answer didn't help. The policy team names the cause, and the question joins the tests.\n"
             "Every night a second model reads 5% of the answers and sends bad ones to the same list. Tonight it reads all of them.")

    def run(self) -> None:
        self._tidy()
        chat = self.customer()
        for question in QUESTIONS:
            reply = self.ask(chat, question)
        chat.rate(reply.turn, helpful=False)
        mona = ReviewerClient(self.settings.assistant, "mona", self.settings.password)
        self.tell.check("The answer waits for the policy team, with the evidence behind it", any(r["turn"] == reply.turn and r["evidence"] for r in mona.waiting()), "tests/assistant/test_feedback.py")
        became_a_test = mona.close(reply.turn, "left out a condition", "returns-en-v2#3", "seal")
        self.tell.check("After the review it is a test that every later version must pass", became_a_test and (self.golden / f"{reply.turn}.json").exists(), "tests/assistant/test_feedback.py")
        self.tell.say("  Starting the nightly grading in Airflow...")
        self.tell.check("The judge agreed with people first, then read the answers", AirflowClient(self.settings.airflow, "nightly_grading").run(900, {"share": 1.0}) == "success", "tests/quality/test_nightly_grading.py")
        self.tell.look("http://localhost:8000/desk (Answers to review) and http://localhost:8088 (nightly_grading)")

    @property
    def golden(self):
        return self.settings.policies.parent / "golden"

    def _tidy(self) -> None:
        """An earlier demo left the same test behind."""
        for path in self.golden.glob("*.json"):
            if json.loads(path.read_text(encoding="utf-8"))["messages"] == QUESTIONS:
                path.unlink()
