from datetime import UTC, datetime

import pytest

from sanad.shared.dates import calendar_days, day_counts, hide_dates, mentions_date, today_in_riyadh


@pytest.mark.parametrize("text", ["2026-12-10", "10/12/2026", "10/12", "10 December 2026", "10th of December", "Dec 10, 2026", "10 ديسمبر", "10 من ديسمبر 2026"])
def test_dates_are_found_and_hidden(text):
    assert calendar_days(text) == {(12, 10)}
    assert hide_dates(f"I bought it on {text} ok") == "I bought it on [DATE] ok"


@pytest.mark.parametrize("text", ["yesterday", "last week", "3 days ago", "أمس", "قبل 3 أيام", "الأسبوع الماضي"])
def test_relative_dates_are_found(text):
    assert mentions_date(f"bought {text}")


@pytest.mark.parametrize("text", ["order 1044", "SKU-4471", "open 24/7", "within 7 days", "it may be broken", "march on"])
def test_ordinary_text_is_not_a_date(text):
    assert not mentions_date(text) and hide_dates(text) == text


def test_day_counts_in_digits_and_words():
    assert day_counts("7 days, fourteen days, two weeks, 30 يوما") == {7, 14, 30}


def test_the_day_changes_at_midnight_in_riyadh():
    assert today_in_riyadh(datetime(2026, 12, 19, 20, 59, tzinfo=UTC)) == "2026-12-19"
    assert today_in_riyadh(datetime(2026, 12, 19, 21, 0, tzinfo=UTC)) == "2026-12-20"
