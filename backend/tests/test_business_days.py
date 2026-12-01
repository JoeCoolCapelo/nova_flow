from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from apps.configuration.business_days import (
    add_business_days,
    count_business_days,
    is_business_day,
    is_within_email_window,
)


def test_is_business_day_excludes_weekends_and_holidays() -> None:
    holidays = {date(2026, 12, 25)}
    assert is_business_day(date(2026, 12, 1), holidays) is True  # Mardi
    assert is_business_day(date(2026, 12, 5), holidays) is False  # Samedi
    assert is_business_day(date(2026, 12, 25), holidays) is False  # Férié


def test_count_business_days_skips_weekends_and_holidays() -> None:
    holidays = {date(2026, 12, 25)}
    # 21 déc (lun) -> 27 déc (dim) = lun, mar, mer, jeu (ven 25 férié, sam 26, dim 27) = 4 jours
    assert count_business_days(date(2026, 12, 21), date(2026, 12, 27), holidays) == 4


def test_count_business_days_rejects_inverted_range() -> None:
    with pytest.raises(ValueError):
        count_business_days(date(2026, 12, 10), date(2026, 12, 5), set())


def test_add_business_days() -> None:
    holidays = {date(2026, 12, 25)}
    # Jeudi 24 déc + 1 jour ouvré = Lundi 28 déc (car 25 férié, 26-27 week-end)
    assert add_business_days(date(2026, 12, 24), 1, holidays) == date(2026, 12, 28)


def test_is_within_email_window() -> None:
    tz = ZoneInfo("Africa/Abidjan")
    holidays = {date(2026, 12, 25)}
    assert is_within_email_window(datetime(2026, 12, 1, 8, 0, tzinfo=tz), "Africa/Abidjan", holidays) is True
    assert is_within_email_window(datetime(2026, 12, 1, 17, 59, tzinfo=tz), "Africa/Abidjan", holidays) is True
    assert is_within_email_window(datetime(2026, 12, 1, 18, 0, tzinfo=tz), "Africa/Abidjan", holidays) is False
    assert is_within_email_window(datetime(2026, 12, 1, 7, 59, tzinfo=tz), "Africa/Abidjan", holidays) is False
    assert is_within_email_window(datetime(2026, 12, 25, 10, 0, tzinfo=tz), "Africa/Abidjan", holidays) is False
