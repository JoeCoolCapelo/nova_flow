from datetime import date
from typing import Any

from apps.configuration.models import Holiday, SystemSetting


def get_holiday_dates(target_year: int | None = None) -> set[date]:
    """Retourne l'ensemble des dates fériées, en projetant les jours récurrents si année fournie."""
    dates: set[date] = set()
    for holiday in Holiday.objects.all().only("date", "is_recurring_annual"):
        dates.add(holiday.date)
        if holiday.is_recurring_annual and target_year is not None:
            try:
                dates.add(date(target_year, holiday.date.month, holiday.date.day))
            except ValueError:
                # 29 février sur une année non bissextile
                continue
    return dates


def get_setting(key: str, default: Any = None) -> Any:
    """Lit un paramètre système configurable ou renvoie sa valeur par défaut."""
    setting = SystemSetting.objects.filter(key=key).only("value").first()
    return setting.value if setting is not None else default
