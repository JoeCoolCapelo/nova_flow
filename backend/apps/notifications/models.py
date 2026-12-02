import uuid

from django.conf import settings
from django.db import models


class EmailStatus(models.TextChoices):
    PENDING = "PENDING", "En attente"
    SENT = "SENT", "Envoyé"
    FAILED = "FAILED", "Échec"
    SKIPPED = "SKIPPED", "Ignoré"


class DelayUnit(models.TextChoices):
    BUSINESS_HOURS = "BUSINESS_HOURS", "Heures ouvrées"
    BUSINESS_DAYS = "BUSINESS_DAYS", "Jours ouvrés"
    CALENDAR_DAYS = "CALENDAR_DAYS", "Jours calendaires"


class Notification(models.Model):
    """Notifications in-app et traçabilité d'envoi email."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    event_type = models.CharField(max_length=64, db_index=True)
    title = models.CharField(max_length=200)
    body = models.TextField()
    related_entity_type = models.CharField(max_length=64, blank=True)
    related_entity_id = models.UUIDField(null=True, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    email_status = models.CharField(
        max_length=16,
        choices=EmailStatus.choices,
        default=EmailStatus.PENDING,
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"], name="notif_recip_read_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.event_type} -> {self.recipient_id}"


class ReminderRule(models.Model):
    """Règles de relance et d'escalade configurables (§7.6 / RG-41)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_code = models.CharField(max_length=64, unique=True)
    recipient_role = models.CharField(max_length=32)
    delay_value = models.PositiveSmallIntegerField()
    delay_unit = models.CharField(max_length=24, choices=DelayUnit.choices)
    escalate_after_value = models.PositiveSmallIntegerField(null=True, blank=True)
    escalate_to_role = models.CharField(max_length=32, blank=True)
    max_reminders = models.PositiveSmallIntegerField(default=3)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "reminder_rules"
        ordering = ["event_code"]

    def __str__(self) -> str:
        return self.event_code


class ReminderLog(models.Model):
    """Verrou d'idempotence garantissant l'absence de doublons et le plafond RG-41."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_code = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64)
    entity_id = models.UUIDField(db_index=True)
    step_number = models.PositiveSmallIntegerField()
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminder_logs",
    )
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reminder_logs"
        unique_together = [("event_code", "entity_id", "step_number")]

    def __str__(self) -> str:
        return f"{self.event_code} #{self.step_number} ({self.entity_id})"
