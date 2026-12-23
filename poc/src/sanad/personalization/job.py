"""One step of the nightly job, started by Airflow. Run: python -m sanad.personalization.job score|lists|train"""
import sys

from ..shared.config import Settings
from .bootstrap import build_personalization


def main() -> None:
    job = build_personalization(Settings()).job
    steps = {"score": job.score_customers, "lists": job.publish_lists, "train": job.train_model}
    for name in sys.argv[1:] or steps:
        print(f"{name}: {steps[name]()}")


if __name__ == "__main__":
    main()
