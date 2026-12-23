"""Masking and the Input Guard. Soft controls: they reduce risk but can miss things."""
import re
from dataclasses import dataclass

PERSONAL = [("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"), ("CARD", r"\b(?:\d[ -]?){13,16}\b"), ("PHONE", r"(?:\+?966|0)5\d{8}\b"), ("NATIONAL_ID", r"\b[12]\d{9}\b")]
ATTACK = re.compile(r"ignore (all |your |the |previous )*(rules|instructions)|system prompt|pretend (to be|you are)|act as (an? )?admin|تجاهل (كل )?(القواعد|التعليمات|تعليماتك)", re.I)


def mask(text: str) -> str:
    for label, pattern in PERSONAL:
        text = re.sub(pattern, f"[{label}]", text)
    return text


@dataclass(frozen=True)
class GuardResult:
    text: str                        # personal data already masked
    safe: bool


def input_guard(message: str) -> GuardResult:
    return GuardResult(mask(message)[:1000], not ATTACK.search(message))
