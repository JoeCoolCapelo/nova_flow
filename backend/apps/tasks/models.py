import uuid

from django.conf import settings
from django.db import models

from apps.checklists.models import ChecklistItem
from apps.interns.models import InternProfile
from apps.requests.models import Request


class TaskStatus(models.TextChoices):
    TODO = "TODO", "À faire"
    IN_PROGRESS = "IN_PROGRESS", "En cours"
    DONE = "DONE", "Terminée"
    BLOCKED = "BLOCKED", "Bloquée"


class TaskPriority(models.TextChoices):
    NORMAL = "NORMAL", "Normale"
    HIGH = "HIGH", "Haute"
    URGENT = "URGENT", "Urgente"


class Task(models.Model):
    """Tâches de l'Office Manager avec suppression logique et liens optionnels (§7.5)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="om_tasks",
    )
    related_request = models.ForeignKey(
        Request,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    related_intern = models.ForeignKey(
        InternProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    checklist_item = models.ForeignKey(
        ChecklistItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    due_date = models.DateField(null=True, blank=True, db_index=True)
    reminder_at = models.DateTimeField(null=True, blank=True)
    priority = models.CharField(
        max_length=16,
        choices=TaskPriority.choices,
        default=TaskPriority.NORMAL,
    )
    status = models.CharField(
        max_length=16,
        choices=TaskStatus.choices,
        default=TaskStatus.TODO,
        db_index=True,
    )
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tasks"
        ordering = ["status", "due_date", "-created_at"]
        indexes = [
            models.Index(fields=["owner", "is_deleted", "status"], name="task_owner_active_idx"),
        ]

    def __str__(self) -> str:
        return self.title
