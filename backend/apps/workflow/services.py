from datetime import timedelta

from django.apps import apps
from django.db import transaction
from django.utils import timezone
from rest_framework import exceptions

from apps.audit.services import record_audit_event
from apps.configuration.business_days import add_business_days
from apps.configuration.services import get_holiday_dates
from apps.identity.models import RoleCode, User
from apps.identity.services import BusinessRuleError
from apps.requests.models import Comment, Request, RequestStatus
from apps.requests.services import MAX_SUBMISSIONS_PER_DAY
from apps.requests.validators import validate_and_enrich_request_data
from apps.services.models import ServiceTeam
from apps.workflow.models import (
    AssignmentStatus,
    RequestAssignment,
    RequestStatusHistory,
    WorkflowScope,
    WorkflowTransition,
)

REQUESTER_ALLOWED_TRANSITIONS = {
    (RequestStatus.DRAFT, RequestStatus.SUBMITTED),
    (RequestStatus.DRAFT, RequestStatus.CANCELLED),
    (RequestStatus.SUBMITTED, RequestStatus.CANCELLED),
    (RequestStatus.INFO_REQUESTED, RequestStatus.SUBMITTED),
    (RequestStatus.INFO_REQUESTED, RequestStatus.CANCELLED),
    (RequestStatus.RESOLVED, RequestStatus.CLOSED),
    (RequestStatus.RESOLVED, RequestStatus.IN_PROGRESS),
}


def _scope_for_request(req: Request) -> str:
    return WorkflowScope.INCIDENT if req.request_type.is_incident else WorkflowScope.STANDARD


def _nominal_handler_role(req: Request) -> str:
    """RG-13 : Les demandes de l'Office Manager (ou Admin) sont routées vers l'Admin."""
    if req.requester.role.code in {RoleCode.OFFICE_MANAGER, RoleCode.ADMIN}:
        return RoleCode.ADMIN
    return RoleCode.OFFICE_MANAGER


def _has_attachments(req: Request) -> bool:
    if not apps.is_installed("apps.attachments"):
        return False
    try:
        AttachmentModel = apps.get_model("attachments", "Attachment")
    except LookupError:
        return False
    return AttachmentModel.objects.filter(request_id=req.id).exclude(scan_status="INFECTED").exists()


def submit_request(*, actor: User, req: Request, ip_address: str | None = None) -> Request:
    """Soumet un brouillon ou renvoie une demande après complément d'information (RG-11, RG-12)."""
    if req.requester_id != actor.id:
        raise exceptions.PermissionDenied("Seul l'auteur peut soumettre sa demande.")

    scope = _scope_for_request(req)
    with transaction.atomic():
        locked = (
            Request.objects.select_for_update(of=("self",))
            .select_related("request_type", "intern_profile", "requester__role")
            .get(id=req.id)
        )
        if locked.status not in {RequestStatus.DRAFT, RequestStatus.INFO_REQUESTED}:
            raise BusinessRuleError(
                {"detail": "Seule une demande en brouillon ou information demandée peut être soumise."}
            )

        transition = WorkflowTransition.objects.filter(
            scope=scope,
            from_status=locked.status,
            to_status=RequestStatus.SUBMITTED,
            is_active=True,
        ).first()
        if transition is None:
            raise BusinessRuleError({"detail": "Transition de soumission non configurée."})

        # RG-11 : max 10 soumissions par jour et par utilisateur
        today = timezone.localdate()
        if locked.status == RequestStatus.DRAFT:
            submissions_today = Request.objects.filter(
                requester=actor,
                submitted_at__date=today,
            ).count()
            if submissions_today >= MAX_SUBMISSIONS_PER_DAY:
                raise BusinessRuleError(
                    {"detail": f"Limite quotidienne atteinte ({MAX_SUBMISSIONS_PER_DAY} soumissions/jour) (RG-11)."}
                )

        # Revalidation complète incluant justificatifs obligatoires à la soumission (RG-30, RG-31)
        validated_data, access_expires_at = validate_and_enrich_request_data(
            request_type=locked.request_type,
            raw_data=locked.data,
            requester=actor,
            intern_profile=locked.intern_profile,
            exclude_request_id=locked.id,
            is_submitting=True,
            has_attachment=_has_attachments(locked),
        )

        old_status = locked.status
        locked.data = validated_data
        locked.access_expires_at = access_expires_at
        locked.status = RequestStatus.SUBMITTED
        if locked.submitted_at is None:
            locked.submitted_at = timezone.now()
        locked.save()

        RequestStatusHistory.objects.create(
            request=locked,
            from_status=old_status,
            to_status=RequestStatus.SUBMITTED,
            actor=actor,
        )
        record_audit_event(
            action="REQUEST_SUBMITTED",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"status": old_status},
            new_values={"status": RequestStatus.SUBMITTED, "reference_number": locked.reference_number},
            ip_address=ip_address,
        )
    return locked


def take_charge_request(*, actor: User, req: Request, ip_address: str | None = None) -> Request:
    """Prise en charge exclusive avec verrou pessimiste PostgreSQL (RG-13, RG-14)."""
    if req.requester_id == actor.id:
        raise exceptions.PermissionDenied("Personne ne peut prendre en charge sa propre demande (RG-13).")

    nominal_role = _nominal_handler_role(req)
    if actor.role.code != nominal_role:
        raise exceptions.PermissionDenied(
            f"Cette demande relève du rôle {nominal_role}. Utilisez la dérogation motivée si applicable."
        )

    scope = _scope_for_request(req)
    with transaction.atomic():
        locked = Request.objects.select_for_update().select_related("request_type").get(id=req.id)
        if locked.status != RequestStatus.SUBMITTED:
            raise BusinessRuleError({"detail": "Seule une demande au statut Soumise peut être prise en charge."})
        if locked.assigned_handler_id is not None:
            raise BusinessRuleError({"detail": "Cette demande est déjà prise en charge (RG-14)."})

        transition_exists = WorkflowTransition.objects.filter(
            scope=scope,
            from_status=RequestStatus.SUBMITTED,
            to_status=RequestStatus.IN_PROGRESS,
            allowed_role_code=nominal_role,
            is_active=True,
        ).exists()
        if not transition_exists:
            raise BusinessRuleError({"detail": "Transition de prise en charge non autorisée."})

        locked.status = RequestStatus.IN_PROGRESS
        locked.assigned_handler = actor
        locked.save(update_fields=["status", "assigned_handler", "updated_at"])

        RequestStatusHistory.objects.create(
            request=locked,
            from_status=RequestStatus.SUBMITTED,
            to_status=RequestStatus.IN_PROGRESS,
            actor=actor,
        )
        record_audit_event(
            action="REQUEST_TAKEN_IN_CHARGE",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"status": RequestStatus.SUBMITTED},
            new_values={"status": RequestStatus.IN_PROGRESS, "assigned_handler": str(actor.id)},
            ip_address=ip_address,
        )
    return locked


def _apply_transition(
    *,
    locked: Request,
    actor: User,
    to_status: str,
    comment: str,
    reason: str,
    is_admin_override: bool,
    ip_address: str | None,
) -> Request:
    scope = _scope_for_request(locked)
    from_status = locked.status
    now = timezone.now()

    if from_status in {RequestStatus.CLOSED, RequestStatus.CANCELLED}:
        raise BusinessRuleError({"detail": "Une demande clôturée ou annulée est définitivement figée."})

    is_requester_transition = (from_status, to_status) in REQUESTER_ALLOWED_TRANSITIONS and not is_admin_override
    if not is_requester_transition and not is_admin_override:
        if locked.requester_id == actor.id:
            raise exceptions.PermissionDenied("Personne ne peut traiter sa propre demande (RG-13).")
        if actor.role.code != _nominal_handler_role(locked):
            raise exceptions.PermissionDenied("Rôle non autorisé pour cette transition.")

    # Vérifie que la transition existe dans la table déclarative
    matching_transitions = WorkflowTransition.objects.filter(
        scope=scope,
        from_status=from_status,
        to_status=to_status,
        is_active=True,
    )
    if not matching_transitions.exists():
        raise BusinessRuleError(
            {"detail": f"Transition non autorisée de {from_status} vers {to_status}."}
        )

    if is_requester_transition and locked.requester_id == actor.id:
        rule = matching_transitions.first()
        if from_status == RequestStatus.RESOLVED and to_status == RequestStatus.IN_PROGRESS:
            # RG-37 : Réouverture dans les 7 jours ouvrés uniquement
            if locked.resolved_at:
                holidays = get_holiday_dates(locked.resolved_at.year) | get_holiday_dates(now.year)
                deadline_date = add_business_days(locked.resolved_at.date(), 7, holidays)
                if timezone.localdate() > deadline_date:
                    raise BusinessRuleError(
                        {"detail": "Le délai de 7 jours ouvrés pour rouvrir cet incident est dépassé (RG-37)."}
                    )
    elif is_admin_override:
        if actor.role.code != RoleCode.ADMIN:
            raise exceptions.PermissionDenied("La dérogation est réservée à l'Administrateur.")
        if locked.requester_id == actor.id:
            raise exceptions.PermissionDenied("Personne ne peut décider de sa propre demande (RG-13).")
        if not reason.strip():
            raise BusinessRuleError({"reason": "Une dérogation administrative exige un motif obligatoire."})
        rule = matching_transitions.first()
    else:
        # Action de traitement nominal par OM (demande stagiaire) ou Admin (demande OM/Admin)
        if locked.requester_id == actor.id:
            raise exceptions.PermissionDenied("Personne ne peut traiter sa propre demande (RG-13).")
        nominal_role = _nominal_handler_role(locked)
        rule = matching_transitions.filter(allowed_role_code=nominal_role).first()
        if rule is None or actor.role.code != nominal_role:
            raise exceptions.PermissionDenied("Rôle non autorisé pour cette transition.")

        if locked.status in {RequestStatus.IN_PROGRESS, RequestStatus.TRANSMITTED}:
            if locked.assigned_handler_id and locked.assigned_handler_id != actor.id:
                raise exceptions.PermissionDenied(
                    "Seule la personne ayant pris en charge cette demande peut la traiter (RG-14)."
                )
        if from_status == RequestStatus.RESOLVED and to_status == RequestStatus.CLOSED:
            if locked.resolved_at and timezone.now() - locked.resolved_at < timedelta(days=7):
                raise BusinessRuleError(
                    {"detail": "Le stagiaire dispose de 7 jours pour confirmer ou rouvrir l'incident."}
                )

    clean_comment = comment.strip()
    clean_reason = reason.strip()

    if rule.requires_comment and not clean_comment:
        raise BusinessRuleError(
            {"comment": "Un commentaire visible du demandeur est obligatoire pour cette transition."}
        )
    if rule.requires_reason and not clean_reason:
        raise BusinessRuleError({"reason": "Un motif obligatoire est requis pour cette transition (RG-15)."})

    if is_admin_override:
        locked.assigned_handler = actor

    locked.status = to_status
    if to_status in {RequestStatus.APPROVED, RequestStatus.REJECTED}:
        locked.decision_at = now
        locked.decision_by = actor
    elif to_status == RequestStatus.INFO_REQUESTED:
        locked.info_requested_at = now
    elif to_status == RequestStatus.RESOLVED:
        locked.resolved_at = now
    elif to_status == RequestStatus.CLOSED:
        locked.closed_at = now
    elif to_status == RequestStatus.CANCELLED:
        locked.cancelled_reason = clean_reason or clean_comment

    locked.save()

    if clean_comment:
        Comment.objects.create(
            request=locked,
            author=actor,
            body=clean_comment,
            is_internal=False,
        )

    history_text = clean_reason if clean_reason else clean_comment
    if is_admin_override and clean_comment:
        history_text = f"[DÉROGATION] {clean_reason} — {clean_comment}"
    elif is_admin_override:
        history_text = f"[DÉROGATION] {clean_reason}"

    RequestStatusHistory.objects.create(
        request=locked,
        from_status=from_status,
        to_status=to_status,
        actor=actor,
        is_admin_override=is_admin_override,
        comment_or_reason=history_text,
    )

    record_audit_event(
        action="ADMIN_REQUEST_OVERRIDE" if is_admin_override else "REQUEST_STATUS_CHANGED",
        entity_type="Request",
        entity_id=locked.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        old_values={"status": from_status},
        new_values={
            "status": to_status,
            "is_admin_override": is_admin_override,
            "reason": clean_reason or None,
        },
        ip_address=ip_address,
    )
    return locked


def execute_transition(
    *,
    actor: User,
    req: Request,
    to_status: str,
    comment: str = "",
    reason: str = "",
    ip_address: str | None = None,
) -> Request:
    with transaction.atomic():
        locked = (
            Request.objects.select_for_update(of=("self",))
            .select_related("request_type", "requester__role")
            .get(id=req.id)
        )
        return _apply_transition(
            locked=locked,
            actor=actor,
            to_status=to_status,
            comment=comment,
            reason=reason,
            is_admin_override=False,
            ip_address=ip_address,
        )


def admin_override_transition(
    *,
    actor: User,
    req: Request,
    to_status: str,
    reason: str,
    comment: str = "",
    ip_address: str | None = None,
) -> Request:
    with transaction.atomic():
        locked = (
            Request.objects.select_for_update(of=("self",))
            .select_related("request_type", "requester__role")
            .get(id=req.id)
        )
        return _apply_transition(
            locked=locked,
            actor=actor,
            to_status=to_status,
            comment=comment,
            reason=reason,
            is_admin_override=True,
            ip_address=ip_address,
        )


def transmit_incident(
    *,
    actor: User,
    req: Request,
    service_team: ServiceTeam,
    contact_name: str,
    contact_email: str = "",
    comment: str = "",
    ip_address: str | None = None,
) -> tuple[Request, RequestAssignment]:
    """Transmet un incident à un service compétent (RG-36)."""
    if not req.request_type.is_incident:
        raise BusinessRuleError({"detail": "Seul un incident peut être transmis via ce circuit."})
    if req.requester_id == actor.id:
        raise exceptions.PermissionDenied("Personne ne peut traiter sa propre demande (RG-13).")
    if not service_team.is_active:
        raise BusinessRuleError({"service_team": "Le service sélectionné est inactif."})

    clean_contact = contact_name.strip()
    if not clean_contact:
        raise BusinessRuleError({"contact_name": "Un contact est obligatoire lors de la transmission (RG-36)."})

    with transaction.atomic():
        locked = (
            Request.objects.select_for_update(of=("self",))
            .select_related("request_type", "requester__role")
            .get(id=req.id)
        )
        if locked.status != RequestStatus.IN_PROGRESS:
            raise BusinessRuleError({"detail": "L'incident doit être En cours de traitement pour être transmis."})
        if locked.assigned_handler_id and locked.assigned_handler_id != actor.id and actor.role.code != RoleCode.ADMIN:
            raise exceptions.PermissionDenied("Incident déjà pris en charge par un autre gestionnaire.")

        locked.status = RequestStatus.TRANSMITTED
        if locked.assigned_handler_id is None:
            locked.assigned_handler = actor
        locked.save(update_fields=["status", "assigned_handler", "updated_at"])

        assignment = RequestAssignment.objects.create(
            request=locked,
            service_team=service_team,
            contact_name=clean_contact,
            contact_email=contact_email.strip(),
            transmitted_by=actor,
            status=AssignmentStatus.PENDING,
        )
        RequestStatusHistory.objects.create(
            request=locked,
            from_status=RequestStatus.IN_PROGRESS,
            to_status=RequestStatus.TRANSMITTED,
            actor=actor,
            comment_or_reason=f"Transmis à {service_team.name} (contact: {clean_contact})",
        )
        if comment.strip():
            Comment.objects.create(request=locked, author=actor, body=comment.strip(), is_internal=False)

        record_audit_event(
            action="INCIDENT_TRANSMITTED",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"service_team": service_team.code, "contact_name": clean_contact},
            ip_address=ip_address,
        )
    return locked, assignment


def lower_incident_priority(
    *,
    actor: User,
    req: Request,
    new_priority: str,
    reason: str,
    ip_address: str | None = None,
) -> Request:
    """Seuls l'Office Manager et l'Admin peuvent baisser la priorité haute d'un incident bloquant (RG-35)."""
    if actor.role.code not in {RoleCode.OFFICE_MANAGER, RoleCode.ADMIN}:
        raise exceptions.PermissionDenied("Action réservée à l'Office Manager ou à l'Administrateur (RG-35).")
    if req.requester_id == actor.id:
        raise exceptions.PermissionDenied("Vous ne pouvez pas modifier la priorité de votre propre incident.")
    clean_reason = reason.strip()
    if not clean_reason:
        raise BusinessRuleError({"reason": "Un motif est obligatoire pour baisser la priorité (RG-35)."})

    with transaction.atomic():
        locked = Request.objects.select_for_update().get(id=req.id)
        old_priority = locked.priority
        locked.priority = new_priority
        locked.priority_override_reason = clean_reason
        locked.save(update_fields=["priority", "priority_override_reason", "updated_at"])

        record_audit_event(
            action="INCIDENT_PRIORITY_UPDATED",
            entity_type="Request",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"priority": old_priority},
            new_values={"priority": new_priority, "reason": clean_reason},
            ip_address=ip_address,
        )
    return locked
