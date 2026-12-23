import json
from dataclasses import asdict
from pathlib import Path

from ..domain.models import AgentVersion, CaseResult, ReleaseRecord, Scores
from ..domain.registry import ReleaseRegistry


class FileRegistry(ReleaseRegistry):
    """One JSON line per tested version."""

    def __init__(self, path: Path):
        self.path = path

    def add(self, record: ReleaseRecord) -> None:
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")

    def history(self, setup: str) -> list[ReleaseRecord]:
        if not self.path.exists():
            return []
        rows = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line]
        records = [ReleaseRecord(AgentVersion(r["version"]["parts"]), r["setup"], Scores(r["scores"]["stages"], r["scores"]["p95_ms"], [CaseResult(**c) for c in r["scores"]["failed"]]), r["released"], r["reasons"]) for r in rows]
        return [r for r in reversed(records) if r.setup == setup]
