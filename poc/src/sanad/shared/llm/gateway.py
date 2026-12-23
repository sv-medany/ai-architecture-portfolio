"""LLM Gateway: the only way to reach a model. Tries hosts in order and skips a sick one."""
import time
from collections.abc import Callable
from dataclasses import replace
from typing import TypeVar

from ..security.guards import mask
from .models import Completion, Message, ModelTurn, ToolSpec
from .ports import ChatModel, ModelUnavailable

T = TypeVar("T")


class LLMGateway:
    def __init__(self, hosts: list[ChatModel], max_failures: int = 3, rest_seconds: float = 60, clock: Callable[[], float] = time.monotonic):
        self.hosts, self.max_failures, self.rest_seconds, self.clock = hosts, max_failures, rest_seconds, clock
        self.failures = {h.name: 0 for h in hosts}
        self.resting_until = {h.name: 0.0 for h in hosts}

    def complete(self, system: str, user: str, schema: dict | None = None) -> Completion:
        return self._first_working(lambda host: Completion(host.complete(system, mask(user), schema), host.name))

    def next_turn(self, messages: list[Message], tools: list[ToolSpec]) -> ModelTurn:
        safe = [replace(m, content=mask(m.content)) for m in messages]
        return self._first_working(lambda host: host.next_turn(safe, tools))

    def _first_working(self, ask: Callable[[ChatModel], T]) -> T:
        for host in self.hosts:
            if self.clock() < self.resting_until[host.name]:
                continue                                       # circuit open
            try:
                result = ask(host)
                self.failures[host.name] = 0
                return result
            except ModelUnavailable:
                self.failures[host.name] += 1
                if self.failures[host.name] >= self.max_failures:
                    self.resting_until[host.name] = self.clock() + self.rest_seconds
        raise ModelUnavailable("no model host is available")
