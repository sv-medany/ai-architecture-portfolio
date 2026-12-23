"""Output Guard: checks a draft before the customer sees it."""
import re

from ...shared.dates import calendar_days, day_counts
from ...shared.security.guards import mask
from .models import Chunk

PROMISE = re.compile(r"(refund|return) (is|has been|was) (approved|accepted|processed)|you will (get|receive) your money|تمت الموافقة على (الاسترداد|الإرجاع)|سيتم رد المبلغ", re.I)


def output_guard(answer: str, chunks: list[Chunk], facts: str = "") -> list[str]:
    """Returns a list of problems. An empty list means the answer may be shown."""
    known = "\n".join([facts, *(c.text for c in chunks)])
    problems = []
    cited = set(re.findall(r"\[([\w-]+-v\d+#\d+)\]", answer))
    if chunks and not cited:
        problems.append("has no source label in square brackets")
    if cited - {c.id for c in chunks}:
        problems.append("cites a source we did not retrieve")
    if calendar_days(answer) - calendar_days(known):
        problems.append("states a date we did not calculate")
    if day_counts(answer) - day_counts(known):
        problems.append("states a number of days that is not in the policy")
    if PROMISE.search(answer):
        problems.append("promises a refund")
    if mask(answer) != answer:
        problems.append("contains personal data")
    return problems
