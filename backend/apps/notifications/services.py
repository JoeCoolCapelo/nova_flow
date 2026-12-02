import logging
import uuid
from datetime import datetime

from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.configuration.business_days import (
    add_business_days,
    count_business_days,
    is_within_email_window,
)
from apps.configuration.services import get_holiday_dates
from apps.identity.models import RoleCode, User
from apps.interns.models import InternProfile, InternshipStatus
from apps.notifications.models import EmailStatus, Notification, ReminderLog, ReminderRule
from apps.requests.models import Request, RequestStatus
from apps.workflow.models import RequestStatusHistory

logger = logging.getLogger(__name__)
MAX_REMINDERS_PER_EVENT = 3


def deliver_notification_email(notification: Notification) -> None:
    """Envoie un email texte sobre sans pièce jointe ni mot de passe (§9.6 / §11)."""
    try:
        send_mail(
            subject=f"[NOVATEC FLOW] {notification.title}",
            message=notification.body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[notification.recipient.email],
            fail_silently=False,
        )
        notification.email_status = EmailStatus.SENT
        notification.sent_at = timezone.now()
        notification.save(update_fields=["email_status", "sent_at"])
    except Exception:
        logger.exception("Échec d'envoi email pour la notification %s", notification.id)
        notification.email_status = EmailStatus.FAILED
        notification.save(update_fields=["email_status"])


def create_notification(
    *,
    recipient: User,
    event_type: str,
    title: str,
    body: str,
    related_entity_type: str = "",
    related_entity_id: uuid.UUID | None = None,
    send_email_now: bool = True,
) -> Notification:
    notif = Notification.objects.create(
        recipient=recipient,
        event_type=event_type,
        title=title[:200],
        body=body,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        email_status=EmailStatus.PENDING if send_email_now else EmailStatus.SKIPPED,
    )
    if send_email_now:
        deliver_notification_email(notif)
    return notif


def send_idempotent_reminder(
    *,
    event_code: str,
    entity_type: str,
    entity_id: uuid.UUID,
    step_number: int,
    recipient: User,
    title: str,
    body: str,
    reference_now: datetime | None = None,
) -> bool:
    """Envoie une relance idempotente dans la fenêtre 8h-18h jours ouvrés (max 3, RG-40/RG-41)."""
    rule = ReminderRule.objects.filter(event_code=event_code, is_active=True).first()
    max_allowed = min(rule.max_reminders, MAX_REMINDERS_PER_EVENT) if rule else MAX_REMINDERS_PER_EVENT
    if step_number < 1 or step_number > max_allowed:
        return False

    now = reference_now or timezone.now()
    holidays = get_holiday_dates(now.year)
    if not is_within_email_window(now, settings.TIME_ZONE, holidays):
        return False

    try:
        with transaction.atomic():
            ReminderLog.objects.create(
                event_code=event_code,
                entity_type=entity_type,
                entity_id=entity_id,
                step_number=step_number,
                recipient=recipient,
            )
    except IntegrityError:
        return False

    create_notification(
        recipient=recipient,
        event_type=event_code,
        title=title,
        body=body,
        related_entity_type=entity_type,
        related_entity_id=entity_id,
        send_email_now=True,
    )
    return True


def _system_actor_for_auto_closure() -> User | None:
    return (
        User.objects.filter(role__code=RoleCode.ADMIN, is_active=True).order_by("created_at").first()
        or User.objects.filter(role__code=RoleCode.OFFICE_MANAGER, is_active=True).first()
    )


def process_auto_closures(*, reference_now: datetime | None = None) -> dict[str, int]:
    """RG-18 (Info demandée 7j ouvrés -> sans suite) et RG-37 (Incident résolu 7j ouvrés -> clôturé)."""
    now = reference_now or timezone.now()
    today = now.astimezone(timezone.get_current_timezone()).date()
    holidays = get_holiday_dates(today.year) | get_holiday_dates(today.year - 1)
    system_actor = _system_actor_for_auto_closure()

    info_closed = 0
    incident_closed = 0

    # RG-18 : Demandes en INFO_REQUESTED sans réponse après 7 jours ouvrés
    info_qs = Request.objects.select_for_update().filter(
        status=RequestStatus.INFO_REQUESTED,
        info_requested_at__isnull=False,
    )
    with transaction.atomic():
        for req in info_qs:
            deadline = add_business_days(req.info_requested_at.date(), 7, holidays)
            if today >= deadline and system_actor is not None:
                req.status = RequestStatus.CANCELLED
                req.cancelled_reason = "sans suite"
                req.save(update_fields=["status", "cancelled_reason", "updated_at"])
                RequestStatusHistory.objects.create(
                    request=req,
                    from_status=RequestStatus.INFO_REQUESTED,
                    to_status=RequestStatus.CANCELLED,
                    actor=system_actor,
                    comment_or_reason="Clôture automatique : sans suite après 7 jours ouvrés (RG-18).",
                )
                record_audit_event(
                    action="REQUEST_AUTO_CANCELLED_NO_RESPONSE",
                    entity_type="Request",
                    entity_id=req.id,
                    old_values={"status": RequestStatus.INFO_REQUESTED},
                    new_values={"status": RequestStatus.CANCELLED, "reason": "sans suite"},
                )
                info_closed += 1

    # RG-37 : Incidents en RESOLVED sans réponse après 7 jours ouvrés
    resolved_qs = Request.objects.select_for_update().filter(
        status=RequestStatus.RESOLVED,
        resolved_at__isnull=False,
    )
    with transaction.atomic():
        for req in resolved_qs:
            deadline = add_business_days(req.resolved_at.date(), 7, holidays)
            if today >= deadline and system_actor is not None:
                req.status = RequestStatus.CLOSED
                req.closed_at = now
                req.save(update_fields=["status", "closed_at", "updated_at"])
                RequestStatusHistory.objects.create(
                    request=req,
                    from_status=RequestStatus.RESOLVED,
                    to_status=RequestStatus.CLOSED,
                    actor=system_actor,
                    comment_or_reason="Clôture automatique après 7 jours ouvrés sans réouverture (RG-37).",
                )
                record_audit_event(
                    action="INCIDENT_AUTO_CLOSED",
                    entity_type="Request",
                    entity_id=req.id,
                    old_values={"status": RequestStatus.RESOLVED},
                    new_values={"status": RequestStatus.CLOSED},
                )
                incident_closed += 1

    return {"info_requested_cancelled": info_closed, "incidents_closed": incident_closed}


def process_sla_reminders(*, reference_now: datetime | None = None) -> dict[str, int]:
    """Relances et escalades conformes au tableau §7.6 et RG-40/RG-41/RG-42."""
    now = reference_now or timezone.now()
    today = now.astimezone(timezone.get_current_timezone()).date()
    holidays = get_holiday_dates(today.year) | get_holiday_dates(today.year - 1)

    om_users = list(User.objects.filter(role__code=RoleCode.OFFICE_MANAGER, is_active=True))
    admin_users = list(User.objects.filter(role__code=RoleCode.ADMIN, is_active=True))

    reminders_sent = 0
    escalations_sent = 0

    # 1. Demandes Soumises non prises en charge (J+2 relance OM, J+5 escalade Admin)
    for req in Request.objects.select_related("requester").filter(
        status=RequestStatus.SUBMITTED,
        submitted_at__isnull=False,
    ):
        biz_days = max(0, count_business_days(req.submitted_at.date(), today, holidays) - 1)
        if req.is_blocking:
            hours_elapsed = (now - req.submitted_at).total_seconds() / 3600
            if hours_elapsed >= 4:
                for admin in admin_users:
                    if send_idempotent_reminder(
                        event_code="BLOCKING_INCIDENT_ESCALATION",
                        entity_type="Request",
                        entity_id=req.id,
                        step_number=1,
                        recipient=admin,
                        title=f"Escalade incident bloquant {req.reference_number}",
                        body=(
                            f"L'incident bloquant {req.reference_number} ({req.title}) "
                            "n'est toujours pas pris en charge."
                        ),
                        reference_now=now,
                    ):
                        escalations_sent += 1
            elif hours_elapsed >= 2:
                for om in om_users:
                    if send_idempotent_reminder(
                        event_code="BLOCKING_INCIDENT_UNCLAIMED",
                        entity_type="Request",
                        entity_id=req.id,
                        step_number=1,
                        recipient=om,
                        title=f"Relance urgente : incident bloquant {req.reference_number}",
                        body=(
                            f"L'incident bloquant {req.reference_number} attend une prise en charge "
                            "depuis plus de 2 heures."
                        ),
                        reference_now=now,
                    ):
                        reminders_sent += 1
            continue

        if biz_days >= 5:
            for admin in admin_users:
                if send_idempotent_reminder(
                    event_code="SUBMITTED_ESCALATION",
                    entity_type="Request",
                    entity_id=req.id,
                    step_number=1,
                    recipient=admin,
                    title=f"Escalade demande {req.reference_number}",
                    body=(
                        f"La demande {req.reference_number} ({req.title}) est en attente "
                        f"de prise en charge depuis {biz_days} jours ouvrés."
                    ),
                    reference_now=now,
                ):
                    escalations_sent += 1
        elif biz_days >= 2:
            for om in om_users:
                if om.id != req.requester_id and send_idempotent_reminder(
                    event_code="SUBMITTED_UNCLAIMED",
                    entity_type="Request",
                    entity_id=req.id,
                    step_number=1,
                    recipient=om,
                    title=f"Relance demande en attente {req.reference_number}",
                    body=f"La demande {req.reference_number} ({req.title}) est soumise depuis {biz_days} jours ouvrés.",
                    reference_now=now,
                ):
                    reminders_sent += 1

    # 2. Information demandée : relance stagiaire à J+2 puis J+5
    for req in Request.objects.select_related("requester").filter(
        status=RequestStatus.INFO_REQUESTED,
        info_requested_at__isnull=False,
    ):
        biz_days = max(0, count_business_days(req.info_requested_at.date(), today, holidays) - 1)
        step = 2 if biz_days >= 5 else (1 if biz_days >= 2 else 0)
        if step and send_idempotent_reminder(
            event_code="INFO_REQUESTED",
            entity_type="Request",
            entity_id=req.id,
            step_number=step,
            recipient=req.requester,
            title=f"Complément d'information attendu ({req.reference_number})",
            body=f"Votre demande {req.reference_number} attend une réponse de votre part.",
            reference_now=now,
        ):
            reminders_sent += 1

    # 3. Alertes fin de stage proche (J-30 / J-7) et convention à renouveler (J-15)
    for profile in InternProfile.objects.select_related("user").filter(status=InternshipStatus.ACTIVE):
        days_left = (profile.planned_end_date - today).days
        if days_left in {30, 7}:
            step = 1 if days_left == 30 else 2
            for om in om_users:
                if send_idempotent_reminder(
                    event_code="INTERNSHIP_ENDING",
                    entity_type="InternProfile",
                    entity_id=profile.id,
                    step_number=step,
                    recipient=om,
                    title=f"Fin de stage proche : {profile.user.full_name} (J-{days_left})",
                    body=f"Le stage de {profile.user.full_name} se termine le {profile.planned_end_date:%d/%m/%Y}.",
                    reference_now=now,
                ):
                    reminders_sent += 1

        if profile.convention_end_date:
            conv_days = (profile.convention_end_date - today).days
            if 0 <= conv_days <= 15:
                for om in om_users:
                    if send_idempotent_reminder(
                        event_code="CONVENTION_RENEWAL",
                        entity_type="InternProfile",
                        entity_id=profile.id,
                        step_number=1,
                        recipient=om,
                        title=f"Convention à renouveler : {profile.user.full_name}",
                        body=(
                            f"La convention de {profile.user.full_name} expire le "
                            f"{profile.convention_end_date:%d/%m/%Y}."
                        ),
                        reference_now=now,
                    ):
                        reminders_sent += 1

    return {"reminders_sent": reminders_sent, "escalations_sent": escalations_sent}
