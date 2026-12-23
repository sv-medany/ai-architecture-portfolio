"""Shows which policies are live and what the last changes did."""
from dataclasses import dataclass

from ..domain.models import IngestionRun
from ..domain.ports import VectorIndex
from ..domain.repositories import IngestionRunRepository


@dataclass(frozen=True)
class PolicyStatus:
    live: dict[str, int]             # document version, number of clauses
    runs: list[IngestionRun]


class PolicyStatusService:
    def __init__(self, index: VectorIndex, runs: IngestionRunRepository):
        self.index, self.runs = index, runs

    def now(self, today: str) -> PolicyStatus:
        live: dict[str, int] = {}
        for language in ("en", "ar"):
            for chunk in self.index.in_force(language, today):
                version = chunk.id.partition("#")[0]
                live[version] = live.get(version, 0) + 1
        return PolicyStatus(live, self.runs.latest(5))
