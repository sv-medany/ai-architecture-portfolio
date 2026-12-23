import json
from dataclasses import asdict

import redis

from ..domain.models import Event, LiveActivity, Profile, Segment
from ..domain.ports import FeatureStore

DAY = 24 * 3600


class RedisFeatures(FeatureStore):
    def __init__(self, url: str):
        self.db = redis.Redis.from_url(url, decode_responses=True, socket_timeout=2)

    def publish(self, profiles: list[Profile], lists: dict[str, list[str]]) -> None:
        stale = list(self.db.scan_iter("live:*", count=500))
        with self.db.pipeline(transaction=True) as change:                 # readers see all of last night's results or none
            for profile in profiles:
                change.set(f"profile:{profile.customer_id}", json.dumps(asdict(profile)))
            for name, skus in lists.items():
                change.set(f"top:{name}", json.dumps(skus))
            if stale:
                change.delete(*stale)
            change.execute()

    def profile(self, customer_id: str) -> Profile | None:
        found = self.db.get(f"profile:{customer_id}")
        if not found:
            return None
        row = json.loads(found)
        return Profile(**{**row, "segment": Segment(row["segment"])})

    def top(self, segment: Segment | None) -> list[str]:
        return json.loads(self.db.get(f"top:{segment.value if segment else 'popular'}") or "[]")

    def note(self, events: list[Event]) -> None:
        with self.db.pipeline() as change:
            for event in events:
                key = f"live:{event.customer_id}"
                change.hincrby(key, "events", 1).hset(key, "last_category", event.category).expire(key, DAY)
            change.execute()

    def live(self, customer_id: str) -> LiveActivity:
        found = self.db.hgetall(f"live:{customer_id}")
        return LiveActivity(int(found["events"]), found.get("last_category")) if found else LiveActivity()
