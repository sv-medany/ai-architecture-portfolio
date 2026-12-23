"""Return deadlines, calculated in code so the model never has to."""
import re
from dataclasses import dataclass
from datetime import date, timedelta

from .models import Chunk

WITHIN = re.compile(r"(?:within|خلال)\s+(\d+)\s+(?:days?|أيام|يوما|يومًا|يوم)", re.I)


@dataclass(frozen=True)
class Deadline:
    """The last day a clause applies to one order. The purchase day is day zero."""
    clause: str
    days: int
    last_day: str
    is_open: bool


def deadlines(chunks: list[Chunk], bought: str, today: str) -> list[Deadline]:
    found = []
    for chunk in chunks:
        if match := WITHIN.search(chunk.text):
            last_day = (date.fromisoformat(bought) + timedelta(days=int(match.group(1)))).isoformat()
            found.append(Deadline(chunk.id, int(match.group(1)), last_day, today <= last_day))
    return found
