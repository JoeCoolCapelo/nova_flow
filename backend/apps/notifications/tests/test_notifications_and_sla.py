from datetime import date, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, User
from apps.interns.services import create_intern_profile
from apps.notifications.models import EmailStatus, Notification
from apps.notifications.services import (
    create_notification,
    process_auto_closures,
    process_sla_reminders,
    send_idempotent_reminder,
)
from apps.requests.models import Request, RequestStatus, RequestType
from apps.requests.services import create_request
from apps.workflow.services import execute_transition, submit_request, take_charge_request


@pytest.fixture
def notif_env(db):
    om_role = Role.objects.get(code=RoleCode.OFFICE_MANAGER)
    admin_role = Role.objects.get(code=RoleCode.ADMIN)
    dept = Department.objects.create(code="IT", name="Informatique")

    om = User.objects.create_user(
        email="om@novatec.com",
        password="StrongPassword!1234",
        role=om_role,
        first_name="Eva",
        last_name="OM",
        force_password_change=False,
    )
    admin = User.objects.create_user(
        email="admin@novatec.com",
        password="StrongPassword!1234",
        role=admin_role,
        first_name="Marc",
        last_name="Admin",
        force_password_change=False,
    )
    today = date.today()
    p1, _ = create_intern_profile(
        actor=om,
        email="s1@novatec.com",
        first_name="Awa",
        last_name="Koné",
        phone="",
        department=dept,
        school="INP",
        field_of_study="IT",
        tutor_name="T",
        start_date=today - timedelta(days=5),
        planned_end_date=today + timedelta(days=30),
    )
    p1.user.force_password_change = False
    p1.user.save(update_fields=["force_password_change"])
    return {"om": om, "admin": admin, "p1": p1}


@pytest.mark.django_db
def test_auto_closures_rg18_and_rg37(notif_env) -> None:
    p1 = notif_env["p1"]
    om = notif_env["om"]
    doc_type = RequestType.objects.get(code="ADMIN_DOCUMENT")
    inc_type = RequestType.objects.get(code="INCIDENT_REPORT")

    # Demande mise en INFO_REQUESTED il y a 12 jours calendaires (> 7 jours ouvrés)
    req = create_request(
        actor=p1.user,
        request_type=doc_type,
        title="Convention",
        description="Besoin signature",
        data={"document_type": "convention", "reason": "École"},
    )
    submit_request(actor=p1.user, req=req)
    take_charge_request(actor=om, req=req)
    req = execute_transition(
        actor=om,
        req=req,
        to_status=RequestStatus.INFO_REQUESTED,
        comment="Merci de préciser le destinataire",
    )
    old_moment = datetime(2026, 11, 10, 10, 0, tzinfo=ZoneInfo("Africa/Abidjan"))
    Request.objects.filter(id=req.id).update(info_requested_at=old_moment)

    # Incident mis en RESOLVED il y a 12 jours
    inc = create_request(
        actor=p1.user,
        request_type=inc_type,
        title="Imprimante",
        description="Bourrage",
        data={"category": "imprimante", "location": "Couloir", "is_blocking": False},
    )
    submit_request(actor=p1.user, req=inc)
    take_charge_request(actor=om, req=inc)
    inc = execute_transition(
        actor=om,
        req=inc,
        to_status=RequestStatus.RESOLVED,
        comment="Bourrage dégagé",
    )
    Request.objects.filter(id=inc.id).update(resolved_at=old_moment)

    res = process_auto_closures(reference_now=datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Africa/Abidjan")))
    assert res["info_requested_cancelled"] == 1
    assert res["incidents_closed"] == 1

    req.refresh_from_db()
    inc.refresh_from_db()
    assert req.status == RequestStatus.CANCELLED
    assert req.cancelled_reason == "sans suite"
    assert inc.status == RequestStatus.CLOSED


@pytest.mark.django_db
def test_idempotent_reminders_window_and_smtp_resilience(notif_env) -> None:
    om = notif_env["om"]
    p1 = notif_env["p1"]
    doc_type = RequestType.objects.get(code="ADMIN_DOCUMENT")

    req = create_request(
        actor=p1.user,
        request_type=doc_type,
        title="Attestation",
        description="Test",
        data={"document_type": "attestation", "reason": "Bourse"},
    )

    # Hors fenêtre 8h-18h (ex. 20h00) -> refusé (RG-40)
    night = datetime(2026, 12, 1, 20, 0, tzinfo=ZoneInfo("Africa/Abidjan"))
    assert (
        send_idempotent_reminder(
            event_code="INFO_REQUESTED",
            entity_type="Request",
            entity_id=req.id,
            step_number=1,
            recipient=p1.user,
            title="Relance",
            body="Test",
            reference_now=night,
        )
        is False
    )

    # Dans la fenêtre 10h00 un mardi -> envoyé 1 seule fois malgré 2 appels (idempotence)
    day_time = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Africa/Abidjan"))
    assert (
        send_idempotent_reminder(
            event_code="INFO_REQUESTED",
            entity_type="Request",
            entity_id=req.id,
            step_number=1,
            recipient=p1.user,
            title="Relance",
            body="Test",
            reference_now=day_time,
        )
        is True
    )
    assert (
        send_idempotent_reminder(
            event_code="INFO_REQUESTED",
            entity_type="Request",
            entity_id=req.id,
            step_number=1,
            recipient=p1.user,
            title="Relance",
            body="Test",
            reference_now=day_time,
        )
        is False
    )
    assert len(mail.outbox) == 1

    # Plafond max 3 relances (step=4 refusé RG-41)
    assert (
        send_idempotent_reminder(
            event_code="INFO_REQUESTED",
            entity_type="Request",
            entity_id=req.id,
            step_number=4,
            recipient=p1.user,
            title="Relance 4",
            body="Test",
            reference_now=day_time,
        )
        is False
    )

    # Tolérance panne SMTP (§11) : ne lève pas d'exception
    with patch("apps.notifications.services.send_mail", side_effect=ConnectionError("SMTP down")):
        notif = create_notification(
            recipient=om,
            event_type="TEST_SMTP_FAIL",
            title="Test résilience",
            body="Le serveur mail est indisponible",
        )
    assert notif.email_status == EmailStatus.FAILED

    # Escalade incident bloquant non pris en charge (> 4h ouvrées)
    inc_type = RequestType.objects.get(code="INCIDENT_REPORT")
    blocking_inc = create_request(
        actor=p1.user,
        request_type=inc_type,
        title="Panne réseau totale",
        description="Bloquant",
        data={"category": "reseau_wifi", "location": "Open space", "is_blocking": True},
    )
    submit_request(actor=p1.user, req=blocking_inc)
    Request.objects.filter(id=blocking_inc.id).update(submitted_at=day_time - timedelta(hours=5))
    sla_res = process_sla_reminders(reference_now=day_time)
    assert sla_res["escalations_sent"] >= 1

    # Isolation API notifications par utilisateur (RG-02)
    client = APIClient()
    client.force_authenticate(user=p1.user)
    res_list = client.get("/api/v1/notifications/")
    assert res_list.status_code == 200
    assert all(n["event_type"] != "TEST_SMTP_FAIL" for n in res_list.json()["results"])
    assert Notification.objects.filter(recipient=om).exists()
