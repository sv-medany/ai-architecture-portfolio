"""Finds dates and day counts in English and Arabic text."""
import re
from datetime import UTC, datetime, timedelta, timezone

RIYADH = timezone(timedelta(hours=3))            # Saudi Arabia has no daylight saving time
EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
AR = ["يناير", "فبراير", "مارس", "أبريل|ابريل", "مايو", "يونيو", "يوليو", "أغسطس|اغسطس", "سبتمبر", "أكتوبر|اكتوبر", "نوفمبر", "ديسمبر"]
MONTHS = [rf"{en}|{en[:3]}|{ar}" for en, ar in zip(EN, AR, strict=True)]
MONTH = "(?:" + "|".join(MONTHS) + ")"
YEAR = r"(?:,?\s+(?:of\s+)?\d{4})?"

ISO = r"(?<!\d)\d{4}[-/]\d{1,2}[-/]\d{1,2}(?!\d)"
NUMERIC = r"(?<![\d/.-])(?!24/7)\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?(?![\d/-])"
DAY_MONTH = rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+|من\s+)?{MONTH}\b{YEAR}"
MONTH_DAY = rf"\b{MONTH}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?\b{YEAR}"
CALENDAR = re.compile("|".join((ISO, NUMERIC, DAY_MONTH, MONTH_DAY)), re.I)

UNIT = r"(?:days?|weeks?|months?)"
AR_UNIT = r"(?:أيام|ايام|يوما|يومًا|يوم|أسابيع|اسابيع|أسبوع|اسبوع|أشهر|اشهر|شهر)"
RELATIVE = re.compile(rf"\byesterday\b|\blast (?:week|month|night)\b|\b(?:\d+|a|one|two|three) {UNIT} ago\b|\bأمس\b|\bامبارح\b|(?:قبل|من)\s+(?:\d+\s+)?{AR_UNIT}|{AR_UNIT}\s+(?:الماضي|الماضية|اللي فات)", re.I)

WORDS = {"seven": 7, "fourteen": 14, "thirty": 30, "one week": 7, "a week": 7, "two weeks": 14, "سبعة": 7, "أربعة عشر": 14, "ثلاثين": 30, "أسبوعين": 14}
DAY_COUNT = re.compile(rf"(\d+|{'|'.join(WORDS)})[\s-]*(?:days?|أيام|ايام|يوما|يومًا|يوم)", re.I)
WEEKS = re.compile(r"\b(?:one week|a week|two weeks)\b|أسبوعين", re.I)


def today_in_riyadh(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).astimezone(RIYADH).date().isoformat()


def mentions_date(text: str) -> bool:
    return bool(CALENDAR.search(text) or RELATIVE.search(text))


def hide_dates(text: str) -> str:
    return RELATIVE.sub("[DATE]", CALENDAR.sub("[DATE]", text))


def calendar_days(text: str) -> set[tuple[int, int]]:
    """Every calendar date in the text, as (month, day)."""
    return {day for found in CALENDAR.finditer(text) if (day := _month_and_day(found.group()))}


def day_counts(text: str) -> set[int]:
    counts = {int(n) if n.isdigit() else WORDS[n.lower()] for n in DAY_COUNT.findall(text)}
    return counts | {WORDS[w.lower()] for w in WEEKS.findall(text)}


def _month_and_day(text: str) -> tuple[int, int] | None:
    numbers = [int(n) for n in re.findall(r"\d+", text)]
    if re.fullmatch(ISO, text):
        return numbers[1], numbers[2]
    for number, names in enumerate(MONTHS, 1):
        if re.search(rf"\b(?:{names})\b", text, re.I):
            return number, numbers[0]
    return (numbers[1], numbers[0])               # 27/12 is day first in Saudi Arabia
