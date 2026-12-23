from ..domain.ports import CustomerStore, EventStream, FeatureStore


class CollectService:
    """Moves events from the stream to the Customer Store, and updates live activity."""

    def __init__(self, stream: EventStream, store: CustomerStore, features: FeatureStore):
        self.stream, self.store, self.features = stream, store, features

    def run_once(self, limit: int = 500) -> int:
        events = self.stream.read(limit)
        if events:
            try:
                self.store.add(events)
                self.features.note(events)
            except Exception:
                self.stream.rewind()
                raise
            self.stream.done()                                             # only after both writes, so a crash loses nothing
        return len(events)
