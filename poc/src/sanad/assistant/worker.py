"""Ingestion Worker. Watches the policy folder in its own process. Run: python -m sanad.assistant.worker"""
import time

from ..shared.config import Settings
from ..shared.dates import today_in_riyadh
from ..shared.llm.ports import ModelUnavailable
from .bootstrap import build_services
from .domain.ports import IndexUnavailable


def main() -> None:
    settings = Settings()
    ingestion = build_services(settings).ingestion
    print(f"Watching {settings.policies}", flush=True)
    while True:
        try:
            if run := ingestion.run_if_changed(today_in_riyadh()):
                print(f"{run.status}: {run.clauses} clauses, {run.embedded} embedded, {run.seconds} s. {run.note}", flush=True)
        except (ModelUnavailable, IndexUnavailable) as error:
            print(f"Trying again soon: {error}", flush=True)
        time.sleep(settings.policy_check_seconds)


if __name__ == "__main__":
    main()
