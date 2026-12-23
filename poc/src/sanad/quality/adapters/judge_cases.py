"""Answers with a person's verdict. The judge must agree with them before its scores count."""
import json
from pathlib import Path

from ..domain.judging import Answered, Labelled, Verdict


def labelled_answers(path: Path) -> list[Labelled]:
    file = json.loads(path.read_text(encoding="utf-8"))
    return [Labelled(Answered(row["name"], row["question"], _evidence(row, file["clauses"]), row["answer"], row["language"]), Verdict(row["supported"], row["correct"])) for row in file["cases"]]


def _evidence(row: dict, clauses: dict[str, str]) -> str:
    return "\n".join(part for part in [row["facts"], *(f"[{name}] {clauses[name]}" for name in row["clauses"])] if part)
