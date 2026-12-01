import uuid

from django.db import models
from django.utils import timezone


class AuditLog(models.Model):
    """Journal d'audit immuable (append-only) avec chaînage cryptographique SHA-256 (§6.F / §9.5)."""

    id = models.BigAutoField(primary_key=True)
    event_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    actor_id = models.UUIDField(null=True, blank=True, db_index=True)
    actor_role = models.CharField(max_length=32, blank=True)
    action = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64, db_index=True)
    entity_id = models.UUIDField(null=True, blank=True, db_index=True)
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    previous_hash = models.CharField(max_length=64)
    row_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-id"]
        indexes = [
            models.Index(fields=["actor_id", "-created_at"], name="audit_actor_created_idx"),
            models.Index(fields=["entity_type", "entity_id"], name="audit_entity_idx"),
        ]

    def save(self, *args, **kwargs) -> None:
        if not self._state.adding:
            raise PermissionError("Les entrées du journal d'audit sont immuables.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs) -> tuple[int, dict[str, int]]:
        raise PermissionError("La suppression d'entrées du journal d'audit est interdite.")

    def __str__(self) -> str:
        return f"{self.created_at.isoformat()} | {self.action} | {self.entity_type}"
