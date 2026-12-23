"""Plays the demo against the running system. Run: python -m demo.play [stage ...] [--auto]"""
import sys

from .narrator import Narrator
from .settings import DemoSettings
from .stages import STAGES


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    names, chosen = [stage.name for stage in STAGES], [name for name in sys.argv[1:] if name != "--auto"]
    if unknown := set(chosen) - set(names):
        print(f"Unknown stage: {', '.join(unknown)}. Choose from: {', '.join(names)}")
        return 2
    narrator = Narrator(wait="--auto" not in sys.argv)
    for stage in STAGES:
        if not chosen or stage.name in chosen:
            stage(DemoSettings(), narrator).play()
    return 0 if narrator.summary() else 1


if __name__ == "__main__":
    sys.exit(main())
