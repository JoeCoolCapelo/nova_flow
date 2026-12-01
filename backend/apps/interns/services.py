from datetime import date, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.configuration.services import get_setting
from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, TokenPurpose, User
from apps.identity.services import (
    BusinessRuleError,
    create_one_time_token,
    revoke_all_user_sessions,
)
from apps.interns.models import InternProfile, InternshipStatus

DEFAULT_READ_ONLY_RETENTION_DAYS = 30


def create_intern_profile(
    *,
    actor: User,
    email: str,
    first_name: str,
    last_name: str,
    phone: str,
    department: Department,
    school: str,
    field_of_study: str,
    tutor_name: str,
    start_date: date,
    planned_end_date: date,
    convention_end_date: date | None = None,
    ip_address: str | None = None,
) -> tuple[InternProfile, str]:
    """Crée la fiche stagiaire + le compte Stagiaire + le lien d'invitation 48h (RG-01, §7.1)."""
    if planned_end_date < start_date:
        raise BusinessRuleError(
            {"planned_end_date": "La date de fin prévue doit être supérieure ou égale à la date de début."}
        )

    normalized_email = email.strip().lower()
    if User.objects.filter(email=normalized_email).exists():
        raise BusinessRuleError({"email": "Un compte existe déjà avec cette adresse email (RG-01)."})

    if not department.is_active:
        raise BusinessRuleError({"department": "Le département sélectionné est inactif."})

    intern_role = Role.objects.get(code=RoleCode.INTERN)
    today = timezone.localdate()
    initial_status = InternshipStatus.UPCOMING if start_date > today else InternshipStatus.ACTIVE

    with transaction.atomic():
        user = User.objects.create_user(
            email=normalized_email,
            password=None,
            role=intern_role,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            force_password_change=True,
        )
        profile = InternProfile.objects.create(
            user=user,
            department=department,
            school=school.strip(),
            field_of_study=field_of_study.strip(),
            tutor_name=tutor_name.strip(),
            start_date=start_date,
            planned_end_date=planned_end_date,
            convention_end_date=convention_end_date,
            status=initial_status,
            created_by=actor,
        )
        invitation_token = create_one_time_token(user=user, purpose=TokenPurpose.INVITATION)

        record_audit_event(
            action="INTERN_PROFILE_CREATED",
            entity_type="InternProfile",
            entity_id=profile.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={
                "email": user.email,
                "department": department.code,
                "start_date": start_date.isoformat(),
                "planned_end_date": planned_end_date.isoformat(),
                "status": initial_status,
            },
            ip_address=ip_address,
        )

    return profile, invitation_token


def update_intern_profile_info(
    *,
    actor: User,
    profile: InternProfile,
    first_name: str | None = None,
    last_name: str | None = None,
    phone: str | None = None,
    department: Department | None = None,
    school: str | None = None,
    field_of_study: str | None = None,
    tutor_name: str | None = None,
    convention_end_date: date | None = None,
    ip_address: str | None = None,
) -> InternProfile:
    """Met à jour les informations administratives sans toucher aux dates/statuts (RG-04)."""
    with transaction.atomic():
        locked = InternProfile.objects.select_for_update().select_related("user", "department").get(id=profile.id)
        old_values = {
            "first_name": locked.user.first_name,
            "last_name": locked.user.last_name,
            "department": locked.department.code,
            "school": locked.school,
            "tutor_name": locked.tutor_name,
        }

        user_updated = False
        if first_name is not None:
            locked.user.first_name = first_name.strip()
            user_updated = True
        if last_name is not None:
            locked.user.last_name = last_name.strip()
            user_updated = True
        if phone is not None:
            locked.user.phone = phone.strip()
            user_updated = True
        if user_updated:
            locked.user.save(update_fields=["first_name", "last_name", "phone", "updated_at"])

        if department is not None:
            if not department.is_active:
                raise BusinessRuleError({"department": "Le département sélectionné est inactif."})
            locked.department = department
        if school is not None:
            locked.school = school.strip()
        if field_of_study is not None:
            locked.field_of_study = field_of_study.strip()
        if tutor_name is not None:
            locked.tutor_name = tutor_name.strip()
        if convention_end_date is not None:
            locked.convention_end_date = convention_end_date

        locked.save()
        record_audit_event(
            action="INTERN_PROFILE_UPDATED",
            entity_type="InternProfile",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values=old_values,
            new_values={
                "first_name": locked.user.first_name,
                "last_name": locked.user.last_name,
                "department": locked.department.code,
                "school": locked.school,
                "tutor_name": locked.tutor_name,
            },
            ip_address=ip_address,
        )
    return locked


def update_intern_dates(
    *,
    actor: User,
    profile: InternProfile,
    reason: str,
    planned_end_date: date | None = None,
    actual_end_date: date | None = None,
    ip_address: str | None = None,
) -> InternProfile:
    """Prolongation ou sortie anticipée avec motif obligatoire et journalisation (RG-04)."""
    clean_reason = reason.strip()
    if not clean_reason:
        raise BusinessRuleError({"reason": "Un motif est obligatoire pour modifier les dates de stage (RG-04)."})

    with transaction.atomic():
        locked = InternProfile.objects.select_for_update().select_related("user").get(id=profile.id)
        if locked.status == InternshipStatus.COMPLETED:
            raise BusinessRuleError({"detail": "Impossible de modifier les dates d'un stage déjà clôturé."})

        old_values = {
            "planned_end_date": locked.planned_end_date.isoformat(),
            "actual_end_date": locked.actual_end_date.isoformat() if locked.actual_end_date else None,
        }

        if planned_end_date is not None:
            if planned_end_date < locked.start_date:
                raise BusinessRuleError(
                    {"planned_end_date": "La date de fin prévue ne peut pas précéder la date de début."}
                )
            locked.planned_end_date = planned_end_date

        if actual_end_date is not None:
            if actual_end_date < locked.start_date:
                raise BusinessRuleError(
                    {"actual_end_date": "La date de fin effective ne peut pas précéder la date de début."}
                )
            locked.actual_end_date = actual_end_date

        locked.status_change_reason = clean_reason
        locked.save()

        # Si prolongation au-delà d'aujourd'hui sur un compte passé en lecture seule, réouvrir l'écriture
        today = timezone.localdate()
        if locked.effective_end_date >= today and locked.user.is_read_only and locked.user.is_active:
            User.objects.filter(id=locked.user_id).update(is_read_only=False)
            locked.access_read_only_at = None
            locked.save(update_fields=["access_read_only_at", "updated_at"])

        record_audit_event(
            action="INTERN_DATES_UPDATED",
            entity_type="InternProfile",
            entity_id=locked.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values=old_values,
            new_values={
                "planned_end_date": locked.planned_end_date.isoformat(),
                "actual_end_date": locked.actual_end_date.isoformat() if locked.actual_end_date else None,
                "reason": clean_reason,
            },
            ip_address=ip_address,
        )
    return locked


def sync_intern_lifecycle_statuses(*, reference_date: date | None = None) -> dict[str, int]:
    """Synchronise quotidiennement les transitions temporelles du cycle de vie stagiaire (RG-03)."""
    today = reference_date or timezone.localdate()
    now = timezone.now()
    retention_days = int(
        get_setting(
            "intern_read_only_retention_days",
            getattr(settings, "INTERN_READ_ONLY_RETENTION_DAYS", DEFAULT_READ_ONLY_RETENTION_DAYS),
        )
        or DEFAULT_READ_ONLY_RETENTION_DAYS
    )

    activated = 0
    set_read_only = 0
    deactivated = 0

    with transaction.atomic():
        # 1. À venir -> En cours dès la date de début
        upcoming_qs = InternProfile.objects.filter(
            status=InternshipStatus.UPCOMING,
            start_date__lte=today,
        )
        for profile in upcoming_qs.select_related("user"):
            profile.status = InternshipStatus.ACTIVE
            profile.save(update_fields=["status", "updated_at"])
            activated += 1
            record_audit_event(
                action="INTERN_STATUS_ACTIVATED",
                entity_type="InternProfile",
                entity_id=profile.id,
                old_values={"status": InternshipStatus.UPCOMING},
                new_values={"status": InternshipStatus.ACTIVE},
            )

        # 2. Passage en lecture seule après la date de fin effective
        for profile in InternProfile.objects.select_related("user", "user__role").filter(
            user__is_active=True,
            user__is_read_only=False,
        ):
            if profile.effective_end_date < today:
                User.objects.filter(id=profile.user_id).update(is_read_only=True)
                profile.access_read_only_at = now
                profile.save(update_fields=["access_read_only_at", "updated_at"])
                set_read_only += 1
                record_audit_event(
                    action="INTERN_ACCOUNT_READ_ONLY",
                    entity_type="InternProfile",
                    entity_id=profile.id,
                    new_values={"effective_end_date": profile.effective_end_date.isoformat()},
                )

        # 3. Désactivation automatique après N jours (30 par défaut) sans suppression physique
        for profile in InternProfile.objects.select_related("user", "user__role").filter(
            user__is_active=True,
        ):
            deactivation_date = profile.effective_end_date + timedelta(days=retention_days)
            if today >= deactivation_date:
                User.objects.filter(id=profile.user_id).update(is_active=False)
                profile.deactivated_at = now
                profile.save(update_fields=["deactivated_at", "updated_at"])
                revoke_all_user_sessions(
                    user=profile.user,
                    reason="INTERN_ACCOUNT_AUTO_DEACTIVATED",
                )
                deactivated += 1

    return {
        "activated": activated,
        "set_read_only": set_read_only,
        "deactivated": deactivated,
    }
