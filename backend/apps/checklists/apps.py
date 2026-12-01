from django.apps import AppConfig


class ChecklistsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.checklists"
    verbose_name = "Checklists arrivée et sortie"

    def ready(self) -> None:
        from apps.checklists import signals  # noqa: F401
