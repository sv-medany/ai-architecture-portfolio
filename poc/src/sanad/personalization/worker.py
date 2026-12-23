"""Customer Store consumer. Reads Kafka and writes ClickHouse and Redis. Run: python -m sanad.personalization.worker"""
import time

from ..shared.config import Settings
from .bootstrap import build_personalization


def main() -> None:
    collect = build_personalization(Settings()).collect
    print("Reading shop events", flush=True)
    while True:
        try:
            if count := collect.run_once():
                print(f"Stored {count} events", flush=True)
        except Exception as error:                                         # the stream was rewound, so the batch is read again
            print(f"Trying again soon: {error}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()
