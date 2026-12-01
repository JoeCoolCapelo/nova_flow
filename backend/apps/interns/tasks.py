from celery import shared_task

from apps.interns.services import sync_intern_lifecycle_statuses


@shared_task(name="interns.sync_lifecycle_statuses")
def sync_intern_lifecycle_task() -> dict[str, int]:
    """Tâche quotidienne de synchronisation du cycle de vie des stagiaires (RG-03)."""
    return sync_intern_lifecycle_statuses()
