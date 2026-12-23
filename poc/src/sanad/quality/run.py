"""Release gate. Run: python -m sanad.quality.run   Add --history to see earlier versions."""
import sys
from dataclasses import replace

from ..assistant.bootstrap import build_services, golden_folder, with_policies
from ..campaigns.bootstrap import build_campaigns
from ..shared.config import Settings
from .adapters.file_registry import FileRegistry
from .adapters.judge_cases import labelled_answers
from .adapters.mlflow_registry import MlflowRegistry
from .bootstrap import EVALS, build_judge
from .domain.judging import MINIMUM_KAPPA, Agreement
from .domain.models import CaseResult, ReleaseRecord
from .domain.registry import ReleaseRegistry
from .services.evaluation_service import EvaluationService
from .services.release_service import ReleaseGate
from .services.version_service import current_version


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = Settings()
    setup = "offline" if settings.mode == "offline" else "models"
    registry = MlflowRegistry(settings.mlflow_url) if settings.mlflow_url else FileRegistry(EVALS / "registry.jsonl")
    if "--history" in sys.argv:
        return show_history(registry, setup)
    # Its own private stores, so testing never touches real chats or campaigns.
    private = replace(settings, qdrant_url=":memory:", assistant_database=":memory:", campaigns_database=":memory:")
    campaigns = build_campaigns(private)
    judge = build_judge(settings)
    evaluation = EvaluationService(with_policies(build_services(private), private), campaigns, EVALS, judge, labelled_answers(EVALS / "judge_cases.json"), golden_folder(settings))
    version = current_version(settings, campaigns)
    print(f"Testing agent version {version.id} ({setup})\n")
    results = []
    for result in evaluation.run():
        results.append(result)
        show(result)
    show_judge(evaluation.agreements, judge.name if judge else "none")
    record, previous = ReleaseGate(registry, settings.answer_seconds * 1000).decide(version, setup, evaluation.scores(results))
    summary(record, previous)
    return not record.released


def show(result: CaseResult) -> None:
    print(f"{'PASS' if result.passed else 'FAIL'} | {result.stage:<18} | {result.name}")
    if not result.passed:
        print(f"       {result.detail}")


def show_judge(agreements: list[Agreement], name: str) -> None:
    if not agreements:
        print(f"\nJudge {name}: no verdicts. Is the model installed?")
        return
    print(f"\nJudge {name}, agreement with people's labels (Cohen's kappa, needs {MINIMUM_KAPPA})")
    for found in agreements:
        print(f"  {found.language} {found.question:<10} {found.kappa:.2f} on {found.cases} answers")
    if not all(found.good_enough for found in agreements):
        print("  It agrees too little, so its scores are left out of this release decision.")


def summary(record: ReleaseRecord, previous: ReleaseRecord | None) -> None:
    print(f"\n{'Stage':<20}{'Now':>7}{'Before':>9}")
    for stage, score in record.scores.stages.items():
        before = previous.scores.stages.get(stage) if previous else None
        print(f"{stage:<20}{score:>7.0%}{'-' if before is None else f'{before:.0%}':>9}")
    print(f"{'P95 time':<20}{record.scores.p95_ms:>5.0f}ms, for answers that needed a search or an order")
    if previous:
        changes = record.version.changes_from(previous.version)
        print(f"\nCompared with {previous.version.id}: " + ("nothing changed" if not changes else ""))
        for name, (old, new) in changes.items():
            print(f"  {name}: {old} -> {new}")
    print(f"\nGATE: {'PASS, version ' + record.version.id + ' is released' if record.released else 'FAIL, release blocked'}")
    for reason in record.reasons:
        print(f"  - {reason}")


def show_history(registry: ReleaseRegistry, setup: str) -> int:
    for record in registry.history(setup):
        stages = ", ".join(f"{name} {score:.0%}" for name, score in record.scores.stages.items())
        print(f"{record.version.id} | {'released' if record.released else 'blocked '} | {stages}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
