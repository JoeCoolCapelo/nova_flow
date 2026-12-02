import uuid

from django.conf import settings
from django.db import models

from apps.departments.models import Department
from apps.interns.models import InternProfile
from apps.services.models import ServiceTeam


class RequestFamily(models.TextChoices):
    CURSUS = "CURSUS", "Cursus et encadrement"
    MATERIAL_ENV = "MATERIAL_ENV", "Matériel et environnement"
    INCIDENT = "INCIDENT", "Incidents"
    INTERNSHIP_LIFE = "INTERNSHIP_LIFE", "Vie du stage"


class RequestPriority(models.TextChoices):
    NORMAL = "NORMAL", "Normale"
    HIGH = "HIGH", "Haute"
    URGENT = "URGENT", "Urgente"


class RequestStatus(models.TextChoices):
    DRAFT = "DRAFT", "Brouillon"
    SUBMITTED = "SUBMITTED", "Soumise"
    IN_PROGRESS = "IN_PROGRESS", "En cours de traitement"
    INFO_REQUESTED = "INFO_REQUESTED", "Information demandée"
    TRANSMITTED = "TRANSMITTED", "Transmise"
    RESOLVED = "RESOLVED", "Résolue"
    APPROVED = "APPROVED", "Approuvée"
    REJECTED = "REJECTED", "Rejetée"
    CANCELLED = "CANCELLED", "Annulée"
    CLOSED = "CLOSED", "Clôturée"


class PaymentStatus(models.TextChoices):
    NOT_APPLICABLE = "NOT_APPLICABLE", "Non applicable"
    TO_PAY = "TO_PAY", "À payer"
    PAID = "PAID", "Payé"


class RequestSequence(models.Model):
    """Compteur annuel atomique pour garantir l'unicité sans réutilisation (RG-10)."""

    year = models.PositiveSmallIntegerField(primary_key=True)
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "request_sequences"

    def __str__(self) -> str:
        return f"{self.year}: {self.last_number}"


class RequestType(models.Model):
    """Types de demandes configurables par l'Administrateur avec schéma JSONB strict."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=48, unique=True)
    family = models.CharField(max_length=24, choices=RequestFamily.choices, db_index=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    default_service = models.ForeignKey(
        ServiceTeam,
        on_delete=models.PROTECT,
        related_name="default_request_types",
    )
    is_incident = models.BooleanField(default=False)
    requires_asset_return = models.BooleanField(default=False)
    tracks_payment = models.BooleanField(default=False)
    tracks_access_expiration = models.BooleanField(default=False)
    requires_post_approval_closure = models.BooleanField(default=False)

    json_schema = models.JSONField()
    schema_version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "request_types"
        ordering = ["family", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Request(models.Model):
    """Demande ou signalement d'incident avec champs dynamiques JSONB validés."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=24, unique=True, db_index=True)
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_requests",
    )
    intern_profile = models.ForeignKey(
        InternProfile,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="requests",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="requests",
    )
    request_type = models.ForeignKey(
        RequestType,
        on_delete=models.PROTECT,
        related_name="requests",
    )
    schema_version = models.PositiveIntegerField(default=1)

    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(
        max_length=16,
        choices=RequestPriority.choices,
        default=RequestPriority.NORMAL,
        db_index=True,
    )
    priority_override_reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=24,
        choices=RequestStatus.choices,
        default=RequestStatus.DRAFT,
        db_index=True,
    )
    assigned_handler = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="handled_requests",
    )

    data = models.JSONField(default=dict)
    is_blocking = models.BooleanField(default=False)
    location = models.CharField(max_length=200, blank=True)

    payment_status = models.CharField(
        max_length=16,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_APPLICABLE,
    )
    paid_at = models.DateTimeField(null=True, blank=True)

    requires_asset_return = models.BooleanField(default=False)
    asset_returned_at = models.DateTimeField(null=True, blank=True)
    access_expires_at = models.DateField(null=True, blank=True)

    decision_at = models.DateTimeField(null=True, blank=True)
    decision_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="decided_requests",
    )
    closed_at = models.DateTimeField(null=True, blank=True)
    cancelled_reason = models.TextField(blank=True)

    submitted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    info_requested_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "requests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority", "-created_at"], name="req_queue_idx"),
            models.Index(fields=["requester", "status"], name="req_requester_status_idx"),
            models.Index(fields=["request_type", "location", "status"], name="req_incident_cluster_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} — {self.title}"


class Comment(models.Model):
    """Commentaires immuables et notes internes sur une demande (RG-20)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="request_comments",
    )
    body = models.TextField()
    is_internal = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "comments"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Comment {self.id} ({self.request_id})"

    def save(self, *args, **kwargs) -> None:
        if not self._state.adding:
            raise PermissionError("Les commentaires sont immuables (RG-20).")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs) -> tuple[int, dict[str, int]]:
        raise PermissionError("La suppression d'un commentaire est interdite (RG-20).")
