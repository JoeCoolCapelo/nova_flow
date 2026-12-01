import uuid

from django.conf import settings
from django.db import models


class Holiday(models.Model):
    """Jours fériés utilisés pour les calculs de délais ouvrés (RG-30, RG-40)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField(unique=True)
    label = models.CharField(max_length=150)
    is_recurring_annual = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "holidays"
        ordering = ["date"]

    def __str__(self) -> str:
        return f"{self.date.isoformat()} — {self.label}"


class SystemSetting(models.Model):
    """Paramètres configurables par l'Administrateur."""

    key = models.CharField(max_length=100, primary_key=True)
    value = models.JSONField()
    description = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_settings",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "settings"
        ordering = ["key"]

    def __str__(self) -> str:
        return self.key
