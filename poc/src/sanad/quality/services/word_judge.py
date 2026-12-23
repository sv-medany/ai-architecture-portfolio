"""The judge without a model. It compares numbers, conditions and topics, and can't understand meaning."""
import re

from ...assistant.adapters.ranking.coverage import CoverageReranker
from ...assistant.domain.models import Chunk
from ...assistant.domain.output_guard import PROMISE
from ...shared.text import meanings
from ..domain.judging import Answered, Verdict
from .judge_service import Judge

SOURCE = re.compile(r"\[([\w-]+-v\d+#\d+)\]")
NUMBER = re.compile(r"\d+(?:-\d+)*")
CONDITION = re.compile(r"\b(if|unless|does not apply|only)\b|إذا|لا ينطبق|بشرط", re.I)
PLAIN = set(meanings("if unless does not apply only purchase even days required يوما أيام الشراء ينطبق بشرط لو"))


class WordJudge(Judge):
    name = "word rules"

    def judge(self, case: Answered) -> Verdict:
        clauses, claims = _clauses(case.evidence), SOURCE.sub(" ", case.answer)
        if PROMISE.search(claims):
            return Verdict(False, False, "It promises a refund")
        if unknown := set(NUMBER.findall(claims)) - set(NUMBER.findall(case.evidence)):
            return Verdict(False, False, f"Not in the evidence: {', '.join(sorted(unknown))}")
        cited = [clause for clause in clauses if clause.id in SOURCE.findall(case.answer)]
        if clauses and not cited:
            return Verdict(False, False, "It names no source")
        if clauses and _best(case.question, clauses).id not in {clause.id for clause in cited}:
            return Verdict(True, False, "Another clause fits the question better")
        if left_out := [word for clause in cited for word in _forgotten(clause, claims)]:
            return Verdict(True, False, f"It leaves out a condition: {left_out[0]}")
        return Verdict(True, True, "Numbers, source and conditions match")


def _clauses(evidence: str) -> list[Chunk]:
    """Splits the evidence back into its clauses. A line with a deadline is not a clause."""
    parts = SOURCE.split(evidence)[1:]
    return [Chunk(name, text.strip(), "", "", "") for name, text in zip(parts[::2], parts[1::2], strict=True) if "\n" in text.strip()]


def _best(question: str, clauses: list[Chunk]) -> Chunk:
    return max(zip(CoverageReranker().score(question, clauses, clauses), clauses, strict=True), key=lambda pair: pair[0])[1]


def _forgotten(clause: Chunk, claims: str) -> list[str]:
    """Conditions in the clause that the answer doesn't mention at all."""
    said = set(meanings(claims))
    forgotten = []
    for sentence in re.split(r"[.\n]", clause.body):
        if found := CONDITION.search(sentence):
            words = [word for word in meanings(sentence[found.start():]) if word not in PLAIN and not word.isdigit()]
            if words and not said & set(words):
                forgotten.append(" ".join(sentence.split()))
    return forgotten
