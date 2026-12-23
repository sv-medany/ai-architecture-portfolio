import json
import os
from dataclasses import asdict
from pathlib import Path

from ..domain.models import GoldenCase
from ..domain.ports import GoldenSet


class GoldenFolder(GoldenSet):
    """One small file per case, next to the policies."""

    def __init__(self, folder: Path):
        self.folder = folder

    def add(self, case: GoldenCase) -> None:
        self.folder.mkdir(exist_ok=True)
        path = self.folder / f"{case.name.rpartition(' ')[2]}.json"
        unfinished = path.with_suffix(".writing")
        unfinished.write_text(json.dumps(asdict(case), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(unfinished, path)
