from ..domain.gate import reasons_to_block
from ..domain.models import AgentVersion, ReleaseRecord, Scores
from ..domain.registry import ReleaseRegistry


class ReleaseGate:
    def __init__(self, registry: ReleaseRegistry):
        self.registry = registry

    def decide(self, version: AgentVersion, setup: str, scores: Scores) -> tuple[ReleaseRecord, ReleaseRecord | None]:
        """Returns this version's record and the released version it was compared with."""
        previous = self.registry.last_released(setup)
        reasons = reasons_to_block(scores, setup, previous)
        record = ReleaseRecord(version, setup, scores, not reasons, reasons)
        self.registry.add(record)
        return record, previous
