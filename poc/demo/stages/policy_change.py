import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from threading import Event

from ..clients import AssistantClient, PolicyDesk
from ..today import today
from .base import Stage

DOCUMENTS = Path(__file__).parents[1] / "documents"
NEW, POISONED, INCOMPLETE = "returns-en-v3.md", "returns-en-v4-poisoned.md", "returns-en-v5-incomplete.md"
QUESTION = "Can I return headphones?"
TESTS = "tests/assistant/test_ingestion_service.py"


class Shoppers:
    """Customers who keep chatting while the policy changes."""

    def __init__(self, url: str, people: int):
        self.stopped, self.times, self.errors = Event(), [], []
        self.chats = [AssistantClient(url, f"shopper-{time.time_ns()}-{n}") for n in range(people)]
        self.pool = ThreadPoolExecutor(people)

    def __enter__(self) -> "Shoppers":
        for chat in self.chats:
            self.pool.submit(self._keep_asking, chat)
        return self

    def __exit__(self, *_) -> None:
        self.stopped.set()
        self.pool.shutdown()

    def time(self) -> float:
        times, self.times = self.times, []
        return median(times) if times else 0.0

    def _keep_asking(self, chat: AssistantClient) -> None:
        while not self.stopped.is_set():
            try:
                self.times.append(chat.ask(QUESTION).seconds)
            except Exception as error:
                self.errors.append(error)
            self.stopped.wait(3)                                        # slower than the rate limit


class PolicyChangeStage(Stage):
    name = "policy"
    title = "4. A policy changes while customers are chatting"
    about = "Someone saves a new document: headphones can now be returned within 10 days.\nThe ingestion worker is a separate process, so nobody waits for it."

    def run(self) -> None:
        desk = PolicyDesk(self.settings, self.customer(), DOCUMENTS, today())
        desk.tidy()
        self.tell.check("Before the change the answer is 7 days", "returns-en-v2#3" in self.ask(self.customer(), QUESTION).trace["sources"])
        with Shoppers(self.settings.assistant, 4 if self.settings.offline else 1) as shoppers:
            time.sleep(6 if self.settings.offline else 20)
            before = shoppers.time()
            saved = time.perf_counter()
            run = desk.publish(NEW)["runs"][0]
            waited = time.perf_counter() - saved
            self.tell.detail(f"{run['status']}: {run['clauses']} clauses, {run['embedded']} new, live {waited:.1f} s after saving\n")
            self.tell.check("The new policy is live without a restart", run["status"] == "live" and "returns-en-v3#3" in self.ask(self.customer(), QUESTION).trace["sources"], TESTS)
            self.tell.check("Only the changed clause was embedded again", run["embedded"] <= 1, TESTS)
            self.tell.check("An older order keeps its own policy: still 27 Dec", "2026-12-27" in self.ask(self.customer(), "Can I return order 1044?").answer, TESTS)
            for name, problem in ((POISONED, "hides an instruction for the model"), (INCOMPLETE, "lost its clauses")):
                result = desk.publish(name)
                self.tell.detail(f"{result['runs'][0]['note']}")
                self.tell.check(f"A document that {problem} is rejected, customers keep the good one",
                                result["runs"][0]["status"] == "rejected" and "returns-en-v3" in result["live"], f"{TESTS} and test_ingestion.py")
                desk.withdraw(name)
            during = shoppers.time()
        self.tell.detail(f"middle chat time: {before * 1000:.0f} ms before, {during * 1000:.0f} ms while the documents changed")
        self.tell.check("Customers got an answer every time", not shoppers.errors)
        desk.withdraw(NEW)
        self.tell.detail("The demo document was removed again, so the 7-day policy is back.")
