"""What the judge is asked, and how we check that the judge itself can be trusted."""
from dataclasses import dataclass

MINIMUM_KAPPA = 0.6                     # below this the judge agrees with people too little to count
QUESTIONS = ("supported", "correct")


@dataclass(frozen=True)
class Answered:
    """One answer to judge. It says nothing about the version that wrote it, so the judge is blind."""
    name: str
    question: str
    evidence: str
    answer: str
    language: str


@dataclass(frozen=True)
class Verdict:
    supported: bool                      # every claim is in the evidence
    correct: bool                        # it answers the question and hides no condition
    reason: str = ""


@dataclass(frozen=True)
class Labelled:
    """An answer with the verdict a person gave it."""
    case: Answered
    label: Verdict


@dataclass(frozen=True)
class Agreement:
    language: str
    question: str
    kappa: float
    cases: int

    @property
    def good_enough(self) -> bool:
        return self.kappa >= MINIMUM_KAPPA


def kappa(ours: list[bool], theirs: list[bool]) -> float:
    """Cohen's kappa: agreement beyond luck. 1 is perfect, 0 is what guessing would give."""
    total = len(ours)
    same = sum(a == b for a, b in zip(ours, theirs, strict=True)) / total
    yes_ours, yes_theirs = sum(ours) / total, sum(theirs) / total
    luck = yes_ours * yes_theirs + (1 - yes_ours) * (1 - yes_theirs)
    return 1.0 if luck == 1 else (same - luck) / (1 - luck)


def agreement(labelled: list[Labelled], verdicts: list[Verdict]) -> list[Agreement]:
    """Measured per language, because a judge can be good in English and poor in Arabic."""
    found = []
    for language in sorted({item.case.language for item in labelled}):
        pairs = [(item.label, verdict) for item, verdict in zip(labelled, verdicts, strict=True) if item.case.language == language]
        for question in QUESTIONS:
            score = kappa([getattr(label, question) for label, _ in pairs], [getattr(verdict, question) for _, verdict in pairs])
            found.append(Agreement(language, question, round(score, 2), len(pairs)))
    return found
