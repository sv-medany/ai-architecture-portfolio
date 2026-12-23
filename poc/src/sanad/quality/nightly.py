"""One step of the nightly grading, started by Airflow. Run: python -m sanad.quality.nightly check|grade|alarm [share]"""
import sys

from ..shared.config import Settings
from ..shared.llm.factory import model_factory
from ..shared.llm.ports import ModelUnavailable
from .bootstrap import build_nightly_grading
from .services.nightly_service import QualityAlarm


def main() -> int:
    settings, step = Settings(), sys.argv[1]
    try:
        grading = build_nightly_grading(settings)
        print({"check": grading.check_judge, "alarm": grading.weekly_alarm}[step]() if step != "grade" else grading.grade(float(sys.argv[2])))
        return 0
    except (QualityAlarm, ModelUnavailable) as problem:
        print(f"ALARM: {problem}")
        return 1
    finally:
        if step != "alarm" and settings.mode != "offline":
            wake_the_assistant(settings)


def wake_the_assistant(settings: Settings) -> None:
    """The judge may have pushed the chat model off the graphics card. Load it now, not when the first customer writes."""
    models = model_factory(settings)
    try:
        models.embedder().embed_question("hello")
        for host in models.chat_hosts():
            host.complete("Answer in one word.", "Say hello")
    except ModelUnavailable as problem:
        print(f"The assistant's models did not answer: {problem}")


if __name__ == "__main__":
    sys.exit(main())
