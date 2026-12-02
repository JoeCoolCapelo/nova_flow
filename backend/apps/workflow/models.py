import uuid

from django.conf import settings
from django.db import models

from apps.requests.models import Request
from apps.services.models import ServiceTeam


class WorkflowScope(models.TextChoices):
    STANDARD = "STANDARD", "Demande standard"
    INCIDENT = "INCIDENT", "Incident"


class WorkflowTransition(models.Model):
    """Table déclarative des transitions autorisées (§7.4 / §12)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scope = models.CharField(max_length=16, choices=WorkflowScope.choices, db_index=True)
    from_status = models.CharField(max_length=24, db_index=True)
    to_status = models.CharField(max_length=24, db_index=True)
    allowed_role_code = models.CharField(max_length=32)
    requires_comment = models.BooleanField(default=False)
    requires_reason = models.BooleanField(default=False)
    condition_key = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "workflow_transitions"
        unique_together = [("scope", "from_status", "to_status", "allowed_role_code")]
        ordering = ["scope", "from_status", "to_status"]

    def __str__(self) -> str:
        return f"[{self.scope}] {self.from_status} -> {self.to_status} ({self.allowed_role_code})"


class RequestStatusHistory(models.Model):
    """Historique complet et horodaté de chaque transition et modification de contenu."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=24)
    to_status = models.CharField(max_length=24)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="workflow_actions",
    )
    is_admin_override = models.BooleanField(default=False)
    comment_or_reason = models.TextField(blank=True)
    payload_diff = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "request_status_history"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.request_id}: {self.from_status} -> {self.to_status}"


class AssignmentStatus(models.TextChoices):
    PENDING = "PENDING", "En attente de retour"
    RESPONDED = "RESPONDED", "Retour reçu"
    CLOSED = "CLOSED", "Clôturée"


class RequestAssignment(models.Model):
    """Transmission formelle d'un incident à un service compétent (RG-36)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="assignments")
    service_team = models.ForeignKey(
        ServiceTeam,
        on_delete=models.PROTECT,
        related_name="assignments",
    )
    contact_name = models.CharField(max_length=120)
    contact_email = models.EmailField(blank=True)
    transmitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="transmitted_assignments",
    )
    transmitted_at = models.DateTimeField(auto_now_add=True)
    service_feedback = models.TextField(blank=True)
    feedback_received_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=AssignmentStatus.choices,
        default=AssignmentStatus.PENDING,
    )

    class Meta:
        db_table = "request_assignments"
        ordering = ["-transmitted_at"]

    def __str__(self) -> str:
        return f"{self.request_id} -> {self.service_team_id}"
