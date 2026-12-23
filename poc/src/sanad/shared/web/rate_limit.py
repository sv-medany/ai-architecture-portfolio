import time
from collections.abc import Callable


class RateLimiter:
    """At most `limit` calls per customer in any `window` seconds."""

    def __init__(self, limit: int = 20, window: float = 60, clock: Callable[[], float] = time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.calls: dict[str, list[float]] = {}

    def allow(self, customer_id: str) -> bool:
        now = self.clock()
        recent = [t for t in self.calls.get(customer_id, []) if now - t < self.window]
        allowed = len(recent) < self.limit
        self.calls[customer_id] = recent + [now] * allowed
        return allowed
