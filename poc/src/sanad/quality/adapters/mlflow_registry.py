"""Keeps every tested version in MLflow, so runs can be compared side by side in its web page."""
import json
import re
import time

import httpx

from ..domain.models import AgentVersion, ReleaseRecord, Scores
from ..domain.registry import ReleaseRegistry

EXPERIMENT = "sanad-agent-releases"


class MlflowRegistry(ReleaseRegistry):
    def __init__(self, url: str, http: httpx.Client | None = None):
        self.http = http or httpx.Client(base_url=url, timeout=20)
        self.experiment = self._experiment()

    def add(self, record: ReleaseRecord) -> None:
        now = int(time.time() * 1000)
        run = self._call("runs/create", {"experiment_id": self.experiment, "run_name": f"{record.version.id}-{'released' if record.released else 'blocked'}", "start_time": now})["run"]["info"]["run_id"]
        metrics = {**record.scores.stages, "p95_ms": record.scores.p95_ms}
        self._call("runs/log-batch", {
            "run_id": run,
            "params": [{"key": name, "value": value} for name, value in record.version.parts.items()],
            "metrics": [{"key": _metric(name), "value": value, "timestamp": now, "step": 0} for name, value in metrics.items()],
            "tags": [{"key": "setup", "value": record.setup}, {"key": "released", "value": str(record.released).lower()}, {"key": "version", "value": record.version.id},
                     {"key": "stages", "value": json.dumps(record.scores.stages)}, {"key": "reasons", "value": json.dumps(record.reasons)}]})
        self._call("runs/update", {"run_id": run, "status": "FINISHED" if record.released else "FAILED", "end_time": int(time.time() * 1000)})

    def history(self, setup: str) -> list[ReleaseRecord]:
        found = self._call("runs/search", {"experiment_ids": [self.experiment], "filter": f"tags.setup = '{setup}'", "order_by": ["attributes.start_time DESC"], "max_results": 100})
        return [self._record(run) for run in found.get("runs", [])]

    def _record(self, run: dict) -> ReleaseRecord:
        data = run["data"]
        tags, metrics = ({row["key"]: row["value"] for row in data.get(kind, [])} for kind in ("tags", "metrics"))
        version = AgentVersion({row["key"]: row["value"] for row in data.get("params", [])})
        return ReleaseRecord(version, tags["setup"], Scores(json.loads(tags["stages"]), metrics["p95_ms"]), tags["released"] == "true", json.loads(tags["reasons"]))

    def _experiment(self) -> str:
        found = self.http.get("/api/2.0/mlflow/experiments/get-by-name", params={"experiment_name": EXPERIMENT})
        if found.status_code == 200:
            return found.json()["experiment"]["experiment_id"]
        return self._call("experiments/create", {"name": EXPERIMENT})["experiment_id"]

    def _call(self, path: str, body: dict) -> dict:
        return self.http.post(f"/api/2.0/mlflow/{path}", json=body).raise_for_status().json()


def _metric(name: str) -> str:
    """MLflow refuses brackets and most other signs in a name."""
    return re.sub(r"\W+", "_", name.replace("@", "_at_")).strip("_")
