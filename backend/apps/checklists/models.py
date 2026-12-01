import uuid

from django.conf import settings
from django.db import models

from apps.interns.models import InternProfile


class ChecklistType(models.TextChoices):
    ARRIVAL = "ARRIVAL", "Arrivée"
    EXIT = "EXIT", "Sortie"


class ChecklistTemplate(models.Model):
    """Modèles configurables des points de checklist d'arrivée et de sortie (§7.2)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    checklist_type = models.CharField(max_length=16, choices=ChecklistType.choices, db_index=True)
    label = models.CharField(max_length=200)
    is_required = models.BooleanField(default=True)
    generates_task = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "checklist_templates"
        ordering = ["checklist_type", "sort_order", "label"]

    def __str__(self) -> str:
        return f"[{self.get_checklist_type_display()}] {self.label}"


class ChecklistItem(models.Model):
    """Points de suivi concrets rattachés à un stagiaire (date et auteur tracés)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    intern_profile = models.ForeignKey(
        InternProfile,
        on_delete=models.CASCADE,
        related_name="checklist_items",
    )
    template = models.ForeignKey(
        ChecklistTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
    )
    checklist_type = models.CharField(max_length=16, choices=ChecklistType.choices, db_index=True)
    label = models.CharField(max_length=200)
    is_required = models.BooleanField(default=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_checklist_items",
    )
    generates_task = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "checklist_items"
        ordering = ["checklist_type", "sort_order", "created_at"]
        indexes = [
            models.Index(fields=["intern_profile", "checklist_type"], name="chk_intern_type_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.intern_profile_id} — {self.label}"
