import hashlib
import json
import uuid
from datetime import datetime
from typing import Any

from django.db import connection, transaction
from django.utils import timezone

from apps.audit.models import AuditLog

GENESIS_HASH = "0" * 64
SENSITIVE_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "new_password",
        "old_password",
        "token",
        "access_token",
        "refresh_token",
        "mfa_secret",
        "mfa_secret_encrypted",
        "secret",
    }
)


def sanitize_audit_payload(payload: dict[str, Any] | None) -> dict[str, Any] | None:
    """Supprime ou masque toute clé sensible avant enregistrement en audit."""
    if payload is None:
        return None
    sanitized: dict[str, Any] = {}
    for key, value in payload.items():
        if key.lower() in SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_audit_payload(value)
        else:
            sanitized[key] = value
    return sanitized


def compute_row_hash(
    *,
    previous_hash: str,
    event_uuid: uuid.UUID,
    created_at: datetime,
    actor_id: uuid.UUID | None,
    actor_role: str,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    old_values: dict[str, Any] | None,
    new_values: dict[str, Any] | None,
    ip_address: str | None,
) -> str:
    """Calcule l'empreinte SHA-256 déterministe d'une ligne d'audit."""
    canonical = json.dumps(
        {
            "previous_hash": previous_hash,
            "event_uuid": str(event_uuid),
            "created_at": created_at.isoformat(),
            "actor_id": str(actor_id) if actor_id else None,
            "actor_role": actor_role,
            "action": action,
            "entity_type": entity_type,
            "entity_id": str(entity_id) if entity_id else None,
            "old_values": old_values,
            "new_values": new_values,
            "ip_address": ip_address,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_audit_event(
    *,
    action: str,
    entity_type: str,
    actor_id: uuid.UUID | None = None,
    actor_role: str = "",
    entity_id: uuid.UUID | None = None,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str = "",
) -> AuditLog:
    """Insère un événement chaîné de façon atomique et protégée contre la concurrence."""
    clean_old = sanitize_audit_payload(old_values)
    clean_new = sanitize_audit_payload(new_values)
    event_uuid = uuid.uuid4()
    now = timezone.now()

    with transaction.atomic():
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                # Verrou consultatif dédié à la séquence de chaînage pour éviter toute bifurcation
                cursor.execute("SELECT pg_advisory_xact_lock(90421001);")

        last_entry = AuditLog.objects.order_by("-id").only("row_hash").first()
        previous_hash = last_entry.row_hash if last_entry is not None else GENESIS_HASH

        row_hash = compute_row_hash(
            previous_hash=previous_hash,
            event_uuid=event_uuid,
            created_at=now,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=clean_old,
            new_values=clean_new,
            ip_address=ip_address,
        )

        return AuditLog.objects.create(
            event_uuid=event_uuid,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=clean_old,
            new_values=clean_new,
            ip_address=ip_address,
            user_agent=user_agent[:512],
            previous_hash=previous_hash,
            row_hash=row_hash,
            created_at=now,
        )


def verify_audit_chain() -> tuple[bool, int, int | None]:
    """Vérifie l'intégrité complète du chaînage SHA-256. Retourne (valide, total, id_rupture)."""
    expected_previous = GENESIS_HASH
    checked = 0

    for entry in AuditLog.objects.order_by("id").iterator(chunk_size=500):
        checked += 1
        if entry.previous_hash != expected_previous:
            return False, checked, entry.id

        recomputed = compute_row_hash(
            previous_hash=entry.previous_hash,
            event_uuid=entry.event_uuid,
            created_at=entry.created_at,
            actor_id=entry.actor_id,
            actor_role=entry.actor_role,
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            old_values=entry.old_values,
            new_values=entry.new_values,
            ip_address=entry.ip_address,
        )
        if entry.row_hash != recomputed:
            return False, checked, entry.id

        expected_previous = entry.row_hash

    return True, checked, None
