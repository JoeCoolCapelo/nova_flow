import uuid

from django.conf import settings
from django.db import models

from apps.requests.models import Request


class ScanStatus(models.TextChoices):
    PENDING = "PENDING", "En attente"
    CLEAN = "CLEAN", "Sain"
    INFECTED = "INFECTED", "Infecté"
    ERROR = "ERROR", "Erreur d'analyse"


class AttachmentContext(models.TextChoices):
    REQUEST_DOC = "REQUEST_DOC", "Pièce jointe demande"
    INCIDENT_PHOTO = "INCIDENT_PHOTO", "Photo incident"
    JUSTIFICATIF = "JUSTIFICATIF", "Justificatif"


class Attachment(models.Model):
    """Pièces jointes sécurisées stockées hors du serveur web (MinIO/S3)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_attachments",
    )
    original_filename = models.CharField(max_length=255)
    storage_key = models.CharField(max_length=255, unique=True)
    mime_type = models.CharField(max_length=64)
    size_bytes = models.PositiveIntegerField()
    sha256_checksum = models.CharField(max_length=64)
    scan_status = models.CharField(
        max_length=16,
        choices=ScanStatus.choices,
        default=ScanStatus.PENDING,
        db_index=True,
    )
    exif_stripped = models.BooleanField(default=False)
    context = models.CharField(
        max_length=24,
        choices=AttachmentContext.choices,
        default=AttachmentContext.REQUEST_DOC,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "attachments"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.mime_type})"
