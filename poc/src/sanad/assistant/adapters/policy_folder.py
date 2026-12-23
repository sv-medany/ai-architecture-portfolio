import os
from pathlib import Path

from ..domain.ports import PolicyStore


class PolicyFolder(PolicyStore):
    """The Policy Document Store. A folder here; object storage in production."""

    def __init__(self, folder: Path):
        self.folder = folder

    def documents(self) -> dict[str, str]:
        return {path.name: path.read_text(encoding="utf-8").replace("\r\n", "\n") for path in sorted(self.folder.glob("*.md"))}

    def save(self, name: str, text: str) -> None:
        unfinished = self.folder / f"{name}.uploading"                       # the worker only reads .md files, so never half of one
        unfinished.write_text(text, encoding="utf-8")
        os.replace(unfinished, self.folder / name)

    def remove(self, name: str) -> None:
        (self.folder / name).unlink(missing_ok=True)
