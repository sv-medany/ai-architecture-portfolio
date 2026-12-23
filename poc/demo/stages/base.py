from abc import ABC, abstractmethod
from uuid import uuid4

from ..clients import AssistantClient, Reply
from ..narrator import Narrator
from ..settings import DemoSettings


class Stage(ABC):
    name: str
    title: str
    about: str

    def __init__(self, settings: DemoSettings, narrator: Narrator):
        self.settings, self.tell = settings, narrator

    def play(self) -> None:
        self.tell.start(self.title, self.about)
        try:
            self.run()
        except Exception as error:                                    # one broken stage must not hide the others
            self.tell.check(f"The stage finished without an error ({type(error).__name__}: {error})", False)
        self.tell.pause()

    @abstractmethod
    def run(self) -> None: ...

    def customer(self, customer: str = "c1") -> AssistantClient:
        return AssistantClient(self.settings.assistant, customer, uuid4().hex[:12])        # a fresh conversation

    def ask(self, chat: AssistantClient, message: str) -> Reply:
        self.tell.chat("Customer", message)
        reply = chat.ask(message)
        self.tell.chat("Sanad", reply.answer)
        trace = reply.trace
        parts = [f"road: {', '.join(trace['roads']) or '-'}", f"sources: {', '.join(trace['sources']) or 'none'}"]
        if trace["policy_date"]:
            parts.append(f"policy of: {trace['policy_date']}")
        self.tell.detail(" | ".join([*parts, f"{reply.seconds:.1f} s"]) + "\n")
        return reply
