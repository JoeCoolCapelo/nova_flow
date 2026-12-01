from django.apps import apps
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.checklists.models import ChecklistItem, ChecklistTemplate, ChecklistType
from apps.identity.models import RoleCode, User
from apps.identity.services import BusinessRuleError
from apps.interns.models import InternProfile, InternshipStatus


def instantiate_default_checklists(intern_profile: InternProfile) -> list[ChecklistItem]:
    """Crée les points de checklist d'arrivée et de sortie par défaut pour un nouveau stagiaire."""
    templates = ChecklistTemplate.objects.filter(is_active=True).order_by("checklist_type", "sort_order")
    items = [
        ChecklistItem(
            intern_profile=intern_profile,
            template=tpl,
            checklist_type=tpl.checklist_type,
            label=tpl.label,
            is_required=tpl.is_required,
            generates_task=tpl.generates_task,
            sort_order=tpl.sort_order,
        )
        for tpl in templates
    ]
    return ChecklistItem.objects.bulk_create(items)


def _has_unreturned_assets(intern_profile: InternProfile) -> bool:
    """Vérifie RG-33 si le module requests est déjà migré/actif sans créer de dépendance circulaire."""
    if not apps.is_installed("apps.requests"):
        return False
    try:
        RequestModel = apps.get_model("requests", "Request")
    except LookupError:
        return False
    if not hasattr(RequestModel, "asset_returned_at"):
        return False
    return RequestModel.objects.filter(
        intern_profile=intern_profile,
        requires_asset_return=True,
        status__in=["APPROVED", "CLOSED"],
        asset_returned_at__isnull=True,
    ).exists()


def toggle_checklist_item(
    *,
    actor: User,
    intern_profile: InternProfile,
    item: ChecklistItem,
    is_completed: bool,
    ip_address: str | None = None,
) -> ChecklistItem:
    if item.intern_profile_id != intern_profile.id:
        raise BusinessRuleError({"detail": "Cet élément n'appartient pas à ce stagiaire."})

    with transaction.atomic():
        locked = ChecklistItem.objects.select_for_update().get(id=item.id)
        old_val = locked.is_completed
        locked.is_completed = is_completed
        if is_completed:
            locked.completed_at = timezone.now()
            locked.completed_by = actor
        else:
            locked.completed_at = None
            locked.completed_by = None
        locked.save(update_fields=["is_completed", "completed_at", "completed_by"])

        record_audit_event(
            action="CHECKLIST_ITEM_TOGGLED",
            entity_type="ChecklistItem",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"is_completed": old_val},
            new_values={"is_completed": is_completed, "label": locked.label},
            ip_address=ip_address,
        )
    return locked


def complete_internship(
    *,
    actor: User,
    intern_profile: InternProfile,
    admin_override_reason: str = "",
    ip_address: str | None = None,
) -> InternProfile:
    """Clôture un stage (Terminé) en appliquant RG-06 et RG-33."""
    with transaction.atomic():
        locked = InternProfile.objects.select_for_update().select_related("user").get(id=intern_profile.id)
        if locked.status == InternshipStatus.COMPLETED:
            raise BusinessRuleError({"detail": "Ce stage est déjà terminé."})

        incomplete_required = list(
            ChecklistItem.objects.filter(
                intern_profile=locked,
                checklist_type=ChecklistType.EXIT,
                is_required=True,
                is_completed=False,
            ).values_list("label", flat=True)
        )
        unreturned_assets = _has_unreturned_assets(locked)
        clean_override = admin_override_reason.strip()

        if incomplete_required or unreturned_assets:
            if actor.role.code == RoleCode.ADMIN and clean_override:
                record_audit_event(
                    action="INTERN_COMPLETE_ADMIN_OVERRIDE",
                    entity_type="InternProfile",
                    entity_id=locked.id,
                    actor_id=actor.id,
                    actor_role=actor.role.code,
                    new_values={
                        "reason": clean_override,
                        "incomplete_exit_items": incomplete_required,
                        "unreturned_assets": unreturned_assets,
                    },
                    ip_address=ip_address,
                )
            else:
                errors: dict[str, object] = {}
                if incomplete_required:
                    errors["checklist"] = (
                        "La checklist de sortie doit être complète avant de terminer le stage (RG-06) : "
                        + ", ".join(incomplete_required)
                    )
                if unreturned_assets:
                    errors["assets"] = "Du matériel prêté n'a pas encore été restitué (RG-33)."
                raise BusinessRuleError(errors)

        now = timezone.now()
        today = timezone.localdate()
        old_status = locked.status
        locked.status = InternshipStatus.COMPLETED
        if locked.actual_end_date is None:
            locked.actual_end_date = today
        if clean_override:
            locked.status_change_reason = clean_override
        if not locked.user.is_read_only:
            User.objects.filter(id=locked.user_id).update(is_read_only=True)
            locked.access_read_only_at = now
        locked.save()

        record_audit_event(
            action="INTERN_COMPLETED",
            entity_type="InternProfile",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"status": old_status},
            new_values={
                "status": InternshipStatus.COMPLETED,
                "actual_end_date": locked.actual_end_date.isoformat(),
            },
            ip_address=ip_address,
        )
    return locked


def issue_internship_certificate(
    *,
    actor: User,
    intern_profile: InternProfile,
    ip_address: str | None = None,
) -> InternProfile:
    """Marque l'attestation de stage émise uniquement si les conditions RG-07 sont réunies."""
    with transaction.atomic():
        locked = InternProfile.objects.select_for_update().get(id=intern_profile.id)
        if locked.status != InternshipStatus.COMPLETED:
            raise BusinessRuleError(
                {"detail": "L'attestation ne peut être émise que pour un stage terminé (RG-07)."}
            )
        if _has_unreturned_assets(locked):
            raise BusinessRuleError(
                {"detail": "L'attestation ne peut être émise tant que du matériel reste non restitué (RG-07)."}
            )
        if locked.certificate_issued_at is not None:
            raise BusinessRuleError({"detail": "L'attestation a déjà été émise pour ce stagiaire."})

        locked.certificate_issued_at = timezone.now()
        locked.save(update_fields=["certificate_issued_at", "updated_at"])

        record_audit_event(
            action="INTERN_CERTIFICATE_ISSUED",
            entity_type="InternProfile",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"certificate_issued_at": locked.certificate_issued_at.isoformat()},
            ip_address=ip_address,
        )
    return locked
