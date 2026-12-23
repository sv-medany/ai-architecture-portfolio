"""The numbers behind the segmentation page."""
from collections import Counter
from dataclasses import dataclass

from ..domain.ladder import rung_for
from ..domain.models import LiveActivity, ModelRun, Profile
from ..domain.ports import CustomerStore
from ..domain.segmentation import RULES


@dataclass(frozen=True)
class SegmentSize:
    name: str
    rule: str
    customers: int


@dataclass(frozen=True)
class Overview:
    segments: list[SegmentSize]
    rungs: dict[str, int]
    customers: list[Profile]
    runs: list[ModelRun]


class OverviewService:
    """Staff reporting, so unlike the shop it may read the Customer Store."""

    def __init__(self, store: CustomerStore):
        self.store = store

    def now(self) -> Overview:
        profiles = self.store.profiles()
        sizes = Counter(p.segment for p in profiles)
        rungs = Counter(rung_for(p, LiveActivity()).value for p in profiles)
        return Overview([SegmentSize(name.value, rule, sizes[name]) for name, rule in RULES.items()], dict(rungs), profiles, self.store.runs(5))
