import hashlib
import json
from dataclasses import dataclass, field


@dataclass(frozen=True)
class AgentVersion:
    """Everything that can change how the agents behave. Change any part and it is a new version."""
    parts: dict[str, str]

    @property
    def id(self) -> str:
        return hashlib.sha256(json.dumps(self.parts, sort_keys=True).encode()).hexdigest()[:10]

    def changes_from(self, other: "AgentVersion") -> dict[str, tuple[str, str]]:
        names = sorted({*self.parts, *other.parts})
        return {n: (other.parts.get(n, "-"), self.parts.get(n, "-")) for n in names if other.parts.get(n) != self.parts.get(n)}


@dataclass(frozen=True)
class CaseResult:
    stage: str
    name: str
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class Scores:
    stages: dict[str, float]                     # 0 to 1, higher is better
    p95_ms: float
    failed: list[CaseResult] = field(default_factory=list)


@dataclass(frozen=True)
class ReleaseRecord:
    version: AgentVersion
    setup: str                                   # only versions tested the same way are compared
    scores: Scores
    released: bool
    reasons: list[str]
