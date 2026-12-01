from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

BUSINESS_START_HOUR = 8
BUSINESS_END_HOUR = 18


def is_business_day(day: date, holidays: set[date]) -> bool:
    """Retourne True si le jour est ouvré (lundi-vendredi hors jours fériés)."""
    return day.weekday() < 5 and day not in holidays


def count_business_days(start_date: date, end_date: date, holidays: set[date]) -> int:
    """Compte le nombre de jours ouvrés inclus entre start_date et end_date (RG-30)."""
    if end_date < start_date:
        raise ValueError("La date de fin doit être supérieure ou égale à la date de début.")
    total = 0
    current = start_date
    while current <= end_date:
        if is_business_day(current, holidays):
            total += 1
        current += timedelta(days=1)
    return total


def add_business_days(start_date: date, days: int, holidays: set[date]) -> date:
    """Ajoute N jours ouvrés à une date donnée."""
    if days < 0:
        raise ValueError("Le nombre de jours ouvrés doit être positif.")
    current = start_date
    remaining = days
    while remaining > 0:
        current += timedelta(days=1)
        if is_business_day(current, holidays):
            remaining -= 1
    return current


def is_within_email_window(moment: datetime, timezone_name: str, holidays: set[date]) -> bool:
    """Vérifie si l'horodatage est dans la fenêtre d'envoi 8h-18h un jour ouvré (RG-40)."""
    local_dt = moment.astimezone(ZoneInfo(timezone_name))
    if not is_business_day(local_dt.date(), holidays):
        return False
    return time(BUSINESS_START_HOUR, 0) <= local_dt.time() < time(BUSINESS_END_HOUR, 0)
