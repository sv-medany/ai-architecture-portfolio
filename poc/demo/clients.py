"""Uses the system from outside, through the same APIs as the web pages."""
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from .settings import DemoSettings


def wait_for(ready: Callable[[], object], seconds: float) -> object:
    """Asks again until there is an answer or the time is up."""
    end = time.monotonic() + seconds
    while not (answer := ready()) and time.monotonic() < end:
        time.sleep(0.3)
    return answer


@dataclass(frozen=True)
class Reply:
    answer: str
    trace: dict
    seconds: float
    turn: int


class AssistantClient:
    def __init__(self, url: str, customer: str = "c1", conversation: str = "main"):
        self.http = httpx.Client(base_url=url, timeout=120)
        self.http.headers["x-token"] = self.http.get(f"/demo-token/customer/{customer}").json()["token"]
        self.conversation = conversation

    def ask(self, message: str) -> Reply:
        started = time.perf_counter()
        body = self.http.post("/chat", json={"message": message, "conversation": self.conversation}).raise_for_status().json()
        return Reply(body["answer"], body["trace"], time.perf_counter() - started, body["turn"])

    def rate(self, turn: int, helpful: bool) -> None:
        self.http.post("/chat/feedback", json={"turn": turn, "helpful": helpful}).raise_for_status()

    def policies(self) -> dict:
        return self.http.get("/policies").json()


class ReviewerClient:
    def __init__(self, url: str, username: str, password: str):
        self.http = httpx.Client(base_url=url, timeout=20)
        self.http.post("/desk/login", json={"username": username, "password": password}).raise_for_status()

    def waiting(self) -> list[dict]:
        return self.http.get("/desk/reviews").raise_for_status().json()["waiting"]

    def close(self, turn: int, cause: str, source: str, must_say: str) -> bool:
        return self.http.post(f"/desk/reviews/{turn}", json={"cause": cause, "source": source, "must_say": must_say}).raise_for_status().json()["became_a_test"]


class StaffClient:
    def __init__(self, url: str, username: str, password: str):
        self.http = httpx.Client(base_url=url, timeout=180)
        self.signed_in = self.http.post("/login", json={"username": username, "password": password}).is_success

    def campaigns(self) -> list[dict]:
        return self.http.get("/campaigns").json()

    def start(self) -> str:
        return self.http.post("/campaigns").raise_for_status().json()["id"]

    def say(self, campaign: str, message: str) -> dict:
        return self.http.post(f"/campaigns/{campaign}/messages", json={"message": message}).raise_for_status().json()

    def show(self, campaign: str) -> httpx.Response:
        return self.http.get(f"/campaigns/{campaign}")

    def approve(self, campaign: str, version: int, as_lead: bool = False) -> httpx.Response:
        return self.http.post(f"/campaigns/{campaign}/{'lead-approval' if as_lead else 'approval'}", json={"version": version})

    def stop(self, campaign: str) -> None:
        self.http.post(f"/campaigns/{campaign}/stop")


class ShopClient:
    def __init__(self, url: str):
        self.http = httpx.Client(base_url=f"{url}/api", timeout=20)

    def home(self, customer: str) -> dict:
        return self.http.get("/home", params={"customer": customer}).raise_for_status().json()

    def do(self, customer: str, kind: str, sku: str) -> None:
        self.http.post("/events", json={"customer": customer, "kind": kind, "sku": sku}).raise_for_status()

    def customers(self) -> dict:
        return self.http.get("/customers").raise_for_status().json()

    def system(self) -> list[dict]:
        return self.http.get("/system").raise_for_status().json()


class AirflowClient:
    def __init__(self, url: str, dag: str = "nightly_personalization"):
        self.dag = f"/api/v2/dags/{dag}"
        self.http = httpx.Client(base_url=url, timeout=30)
        self.http.headers["authorization"] = f"Bearer {self.http.get('/auth/token').raise_for_status().json()['access_token']}"

    def run(self, seconds: float = 300, settings: dict | None = None) -> str:
        """Starts the nightly job now and waits for the result."""
        self.http.patch(self.dag, json={"is_paused": False}).raise_for_status()
        started = self.http.post(f"{self.dag}/dagRuns", json={"logical_date": None, "conf": settings or {}}).raise_for_status().json()
        run = f"{self.dag}/dagRuns/{started['dag_run_id']}"
        return wait_for(lambda: (state := self.http.get(run).json()["state"]) in ("success", "failed") and state, seconds) or "timeout"


class PolicyDesk:
    """The person who publishes policy documents. Publishing is only saving a file."""

    def __init__(self, settings: DemoSettings, assistant: AssistantClient, documents, today: str):
        self.folder, self.assistant, self.documents, self.today = settings.policies, assistant, documents, today

    def publish(self, name: str) -> dict:
        text = (self.documents / name).read_text(encoding="utf-8").replace("{today}", self.today)
        return self._save(lambda: (self.folder / name).write_text(text, encoding="utf-8"))

    def withdraw(self, name: str) -> dict:
        return self._save(lambda: (self.folder / name).unlink())

    def tidy(self) -> None:
        """Removes files left behind by a demo that was stopped halfway."""
        if left := [path for path in self.documents.glob("*.md") if (self.folder / path.name).exists()]:
            self._save(lambda: [(self.folder / path.name).unlink() for path in left])

    def _save(self, change: Callable[[], object]) -> dict:
        before = self.assistant.policies()
        change()
        after = wait_for(lambda: (now := self.assistant.policies())["runs"] != before["runs"] and now, 120)
        return (after or before) | {"changed": bool(after)}
