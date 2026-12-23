import os
import subprocess
import sys

from .base import Stage


class ReleaseStage(Stage):
    name = "release"
    title = "7. A change that makes the agent worse is not released"
    about = "Every version of the agents runs the same questions. The scores are kept in MLflow.\nFirst the current version, then a version with a badly chosen setting."

    def run(self) -> None:
        good = self._gate({})
        self.tell.detail(good.stdout[good.stdout.rfind("\nStage"):].strip() + "\n")
        self.tell.check("The current version passes the release gate", good.returncode == 0, "python -m sanad.quality.run")
        bad = self._gate({"SANAD_MIN_RELEVANCE": "0.95"})
        self.tell.detail(bad.stdout[bad.stdout.rfind("\nCompared"):].strip() + "\n")
        self.tell.check("A minimum relevance of 0.95 is blocked, with the reasons", bad.returncode == 1 and "GATE: FAIL" in bad.stdout, "tests/quality/test_release_gate.py")
        self.tell.look("http://localhost:5000 (MLflow)")

    def _gate(self, change: dict[str, str]) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-m", "sanad.quality.run"], env=os.environ | change, capture_output=True, text=True, encoding="utf-8")
