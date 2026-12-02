from typing import Any

from django.db import transaction
from django.utils import timezone
from rest_framework import exceptions

from apps.audit.services import record_audit_event
from apps.departments.models import Department
from apps.identity.models import RoleCode, User
from apps.identity.services import BusinessRuleError
from apps.interns.models import InternProfile
from apps.requests.models import (
    Comment,
    PaymentStatus,
    Request,
    RequestPriority,
    RequestSequence,
    RequestStatus,
    RequestType,
)
from apps.requests.validators import validate_and_enrich_request_data

MAX_DRAFTS_PER_USER = 20
MAX_SUBMISSIONS_PER_DAY = 10


def generate_reference_number() -> str:
    """Génère un numéro séquentiel atomique REQ-YYYY-NNNN jamais réutilisé (RG-10)."""
    year = timezone.localdate().year
    with transaction.atomic():
        seq, _ = RequestSequence.objects.select_for_update().get_or_create(
            year=year,
            defaults={"last_number": 0},
        )
        seq.last_number += 1
        seq.save(update_fields=["last_number"])
        return f"REQ-{year}-{seq.last_number:04d}"


def _resolve_intern_profile(user: User) -> InternProfile | None:
    if user.role.code != RoleCode.INTERN:
        return None
    return InternProfile.objects.filter(user=user).select_related("department").first()


def find_potential_duplicates(
    *,
    requester: User,
    request_type: RequestType,
    title: str,
    data: dict[str, Any],
) -> list[dict[str, str]]:
    """Détecte d'éventuelles demandes actives similaires avant soumission (RG-19)."""
    active_statuses = [
        RequestStatus.SUBMITTED,
        RequestStatus.IN_PROGRESS,
        RequestStatus.INFO_REQUESTED,
        RequestStatus.TRANSMITTED,
        RequestStatus.APPROVED,
    ]
    candidates = Request.objects.filter(
        requester=requester,
        request_type=request_type,
        status__in=active_statuses,
    ).only("id", "reference_number", "title", "status", "data")

    matches: list[dict[str, str]] = []
    clean_title = title.strip().lower()
    for req in candidates:
        same_absence_dates = (
            request_type.code == "ABSENCE"
            and req.data.get("start_date") == data.get("start_date")
            and req.data.get("end_date") == data.get("end_date")
        )
        same_title = req.title.strip().lower() == clean_title
        if same_absence_dates or same_title:
            matches.append(
                {
                    "id": str(req.id),
                    "reference_number": req.reference_number,
                    "title": req.title,
                    "status": req.status,
                }
            )
    return matches


def create_request(
    *,
    actor: User,
    request_type: RequestType,
    title: str,
    description: str,
    data: dict[str, Any],
    priority: str = RequestPriority.NORMAL,
    department: Department | None = None,
    ip_address: str | None = None,
) -> Request:
    if not request_type.is_active:
        raise BusinessRuleError({"request_type": "Ce type de demande n'est plus actif."})

    draft_count = Request.objects.filter(requester=actor, status=RequestStatus.DRAFT).count()
    if draft_count >= MAX_DRAFTS_PER_USER:
        raise BusinessRuleError(
            {"detail": f"Nombre maximum de brouillons atteint ({MAX_DRAFTS_PER_USER}) (RG-11)."}
        )

    intern_profile = _resolve_intern_profile(actor)
    resolved_department = department or (intern_profile.department if intern_profile else None)

    validated_data, access_expires_at = validate_and_enrich_request_data(
        request_type=request_type,
        raw_data=data,
        requester=actor,
        intern_profile=intern_profile,
        is_submitting=False,
    )

    is_blocking = bool(validated_data.get("is_blocking", False)) if request_type.is_incident else False
    location = str(validated_data.get("location", "")).strip() if request_type.is_incident else ""

    # RG-35 : Un incident déclaré bloquant reçoit automatiquement la priorité haute
    effective_priority = priority
    if is_blocking and effective_priority == RequestPriority.NORMAL:
        effective_priority = RequestPriority.HIGH

    with transaction.atomic():
        reference = generate_reference_number()
        req = Request.objects.create(
            reference_number=reference,
            requester=actor,
            intern_profile=intern_profile,
            department=resolved_department,
            request_type=request_type,
            schema_version=request_type.schema_version,
            title=title.strip(),
            description=description.strip(),
            priority=effective_priority,
            status=RequestStatus.DRAFT,
            data=validated_data,
            is_blocking=is_blocking,
            location=location,
            payment_status=PaymentStatus.TO_PAY if request_type.tracks_payment else PaymentStatus.NOT_APPLICABLE,
            requires_asset_return=request_type.requires_asset_return,
            access_expires_at=access_expires_at,
        )
        record_audit_event(
            action="REQUEST_CREATED",
            entity_type="Request",
            entity_id=req.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"reference_number": req.reference_number, "type": request_type.code},
            ip_address=ip_address,
        )
    return req


def update_request(
    *,
    actor: User,
    req: Request,
    title: str | None = None,
    description: str | None = None,
    data: dict[str, Any] | None = None,
    priority: str | None = None,
    ip_address: str | None = None,
) -> tuple[Request, dict[str, Any]]:
    """Modifie une demande uniquement si Brouillon ou Information demandée (RG-12)."""
    if req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Vous ne pouvez modifier que vos propres demandes.")
    if req.status not in {RequestStatus.DRAFT, RequestStatus.INFO_REQUESTED}:
        raise BusinessRuleError(
            {"detail": "Après soumission, la demande est figée sauf à l'état « Information demandée » (RG-12)."}
        )

    with transaction.atomic():
        locked = (
            Request.objects.select_for_update(of=("self",))
            .select_related("request_type", "intern_profile")
            .get(id=req.id)
        )
        old_snapshot = {
            "title": locked.title,
            "description": locked.description,
            "priority": locked.priority,
            "data": locked.data,
        }

        if title is not None:
            locked.title = title.strip()
        if description is not None:
            locked.description = description.strip()
        if data is not None:
            validated_data, access_expires_at = validate_and_enrich_request_data(
                request_type=locked.request_type,
                raw_data=data,
                requester=actor,
                intern_profile=locked.intern_profile,
                exclude_request_id=locked.id,
                is_submitting=False,
            )
            locked.data = validated_data
            locked.access_expires_at = access_expires_at
            if locked.request_type.is_incident:
                locked.is_blocking = bool(validated_data.get("is_blocking", False))
                locked.location = str(validated_data.get("location", "")).strip()

        if priority is not None:
            locked.priority = priority
        if locked.is_blocking and locked.priority == RequestPriority.NORMAL:
            locked.priority = RequestPriority.HIGH

        locked.save()

        new_snapshot = {
            "title": locked.title,
            "description": locked.description,
            "priority": locked.priority,
            "data": locked.data,
        }
        diff = {
            k: {"old": old_snapshot[k], "new": new_snapshot[k]}
            for k in old_snapshot
            if old_snapshot[k] != new_snapshot[k]
        }

        if diff:
            record_audit_event(
                action="REQUEST_CONTENT_UPDATED",
                entity_type="Request",
                entity_id=locked.id,
                actor_id=actor.id,
                actor_role=actor.role.code,
                old_values=old_snapshot,
                new_values=new_snapshot,
                ip_address=ip_address,
            )
    return locked, diff


def delete_draft_request(*, actor: User, req: Request, ip_address: str | None = None) -> None:
    if req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Accès refusé.")
    if req.status != RequestStatus.DRAFT:
        raise BusinessRuleError({"detail": "Seul un brouillon peut être supprimé (RG-11)."})
    ref = req.reference_number
    req_id = req.id
    req.delete()
    record_audit_event(
        action="REQUEST_DRAFT_DELETED",
        entity_type="Request",
        entity_id=req_id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        old_values={"reference_number": ref},
        ip_address=ip_address,
    )


def add_comment(
    *,
    actor: User,
    req: Request,
    body: str,
    is_internal: bool = False,
    ip_address: str | None = None,
) -> Comment:
    if is_internal and actor.role.code not in {RoleCode.OFFICE_MANAGER, RoleCode.ADMIN}:
        raise exceptions.PermissionDenied("Les notes internes sont réservées à l'Office Manager et à l'Admin (RG-20).")
    if actor.role.code == RoleCode.INTERN and req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Vous ne pouvez commenter que vos propres demandes.")

    clean_body = body.strip()
    if not clean_body:
        raise BusinessRuleError({"body": "Le commentaire ne peut pas être vide."})

    comment = Comment.objects.create(
        request=req,
        author=actor,
        body=clean_body,
        is_internal=is_internal,
    )
    record_audit_event(
        action="REQUEST_INTERNAL_NOTE_ADDED" if is_internal else "REQUEST_COMMENT_ADDED",
        entity_type="Comment",
        entity_id=comment.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        new_values={"request_id": str(req.id), "is_internal": is_internal},
        ip_address=ip_address,
    )
    return comment


def update_payment_status(
    *,
    actor: User,
    req: Request,
    payment_status: str,
    paid_at=None,
    ip_address: str | None = None,
) -> Request:
    """Suivi séparé du paiement d'un remboursement ou achat (RG-32)."""
    if req.requester_id == actor.id:
        raise exceptions.PermissionDenied("Vous ne pouvez pas mettre à jour le paiement de votre propre demande.")
    if not req.request_type.tracks_payment:
        raise BusinessRuleError({"detail": "Ce type de demande ne gère pas de suivi de paiement."})
    if req.status not in {RequestStatus.APPROVED, RequestStatus.CLOSED}:
        raise BusinessRuleError({"detail": "Le paiement ne peut être suivi que sur une demande approuvée."})

    with transaction.atomic():
        locked = Request.objects.select_for_update().get(id=req.id)
        old_status = locked.payment_status
        locked.payment_status = payment_status
        if payment_status == PaymentStatus.PAID:
            locked.paid_at = paid_at or timezone.now()
        else:
            locked.paid_at = None
        locked.save(update_fields=["payment_status", "paid_at", "updated_at"])

        record_audit_event(
            action="REQUEST_PAYMENT_UPDATED",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"payment_status": old_status},
            new_values={"payment_status": locked.payment_status},
            ip_address=ip_address,
        )
    return locked


def mark_asset_returned(
    *,
    actor: User,
    req: Request,
    returned_at=None,
    ip_address: str | None = None,
) -> Request:
    """Enregistre la restitution du matériel prêté (RG-33)."""
    if not req.requires_asset_return:
        raise BusinessRuleError({"detail": "Cette demande ne porte pas sur un prêt de matériel."})
    if req.status not in {RequestStatus.APPROVED, RequestStatus.CLOSED}:
        raise BusinessRuleError({"detail": "La restitution ne s'applique qu'aux prêts approuvés."})

    with transaction.atomic():
        locked = Request.objects.select_for_update().get(id=req.id)
        locked.asset_returned_at = returned_at or timezone.now()
        locked.save(update_fields=["asset_returned_at", "updated_at"])

        record_audit_event(
            action="REQUEST_ASSET_RETURNED",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"asset_returned_at": locked.asset_returned_at.isoformat()},
            ip_address=ip_address,
        )
    return locked
