import hashlib
import os
import uuid

from django.utils import timezone
from rest_framework import exceptions

from apps.attachments.models import Attachment, AttachmentContext, ScanStatus
from apps.attachments.security import scan_bytes_with_clamav, validate_and_sanitize_upload
from apps.attachments.storage import delete_object, generate_presigned_download_url, upload_object
from apps.audit.services import record_audit_event
from apps.identity.models import User
from apps.identity.services import BusinessRuleError
from apps.requests.models import Request, RequestStatus


def upload_attachment(
    *,
    actor: User,
    req: Request,
    uploaded_file,
    context: str = AttachmentContext.REQUEST_DOC,
    ip_address: str | None = None,
) -> Attachment:
    if req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Seul l'auteur peut ajouter des pièces jointes à sa demande.")
    if req.status not in {RequestStatus.DRAFT, RequestStatus.INFO_REQUESTED}:
        raise BusinessRuleError(
            {"detail": "Les pièces jointes ne peuvent être ajoutées qu'en Brouillon ou Information demandée."}
        )

    raw_bytes = uploaded_file.read()
    sanitized = validate_and_sanitize_upload(
        raw_bytes=raw_bytes,
        is_incident=req.request_type.is_incident,
    )

    is_clean = scan_bytes_with_clamav(sanitized.content)
    if not is_clean:
        record_audit_event(
            action="ATTACHMENT_MALWARE_DETECTED",
            entity_type="Request",
            entity_id=req.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"filename": os.path.basename(uploaded_file.name)[:120]},
            ip_address=ip_address,
        )
        raise BusinessRuleError({"file": "Fichier rejeté par l'analyse antivirus."})

    now = timezone.now()
    storage_key = f"attachments/{now:%Y/%m}/{uuid.uuid4()}.{sanitized.extension}"
    checksum = hashlib.sha256(sanitized.content).hexdigest()
    safe_original = os.path.basename(uploaded_file.name)[:255] or f"fichier.{sanitized.extension}"

    upload_object(
        storage_key=storage_key,
        content=sanitized.content,
        content_type=sanitized.mime_type,
    )

    attachment = Attachment.objects.create(
        request=req,
        uploaded_by=actor,
        original_filename=safe_original,
        storage_key=storage_key,
        mime_type=sanitized.mime_type,
        size_bytes=len(sanitized.content),
        sha256_checksum=checksum,
        scan_status=ScanStatus.CLEAN,
        exif_stripped=sanitized.exif_stripped,
        context=AttachmentContext.INCIDENT_PHOTO if req.request_type.is_incident else context,
    )

    record_audit_event(
        action="ATTACHMENT_UPLOADED",
        entity_type="Attachment",
        entity_id=attachment.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        new_values={
            "request_id": str(req.id),
            "mime_type": sanitized.mime_type,
            "size_bytes": len(sanitized.content),
            "exif_stripped": sanitized.exif_stripped,
        },
        ip_address=ip_address,
    )
    return attachment


def get_signed_download_url(
    *,
    actor: User,
    attachment: Attachment,
    ip_address: str | None = None,
) -> str:
    if attachment.scan_status != ScanStatus.CLEAN:
        raise BusinessRuleError({"detail": "Téléchargement interdit : fichier non validé par l'antivirus."})

    url = generate_presigned_download_url(
        storage_key=attachment.storage_key,
        original_filename=attachment.original_filename,
        expires_in_seconds=300,
    )
    record_audit_event(
        action="ATTACHMENT_ACCESSED",
        entity_type="Attachment",
        entity_id=attachment.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        new_values={
            "request_id": str(attachment.request_id),
            "context": attachment.context,
        },
        ip_address=ip_address,
    )
    return url


def delete_attachment(*, actor: User, attachment: Attachment, ip_address: str | None = None) -> None:
    req = attachment.request
    if req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Accès refusé.")
    if req.status not in {RequestStatus.DRAFT, RequestStatus.INFO_REQUESTED}:
        raise BusinessRuleError({"detail": "Suppression impossible après soumission."})

    att_id = attachment.id
    key = attachment.storage_key
    attachment.delete()
    delete_object(storage_key=key)

    record_audit_event(
        action="ATTACHMENT_DELETED",
        entity_type="Attachment",
        entity_id=att_id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        ip_address=ip_address,
    )
