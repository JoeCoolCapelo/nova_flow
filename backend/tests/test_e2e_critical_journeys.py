import io
from datetime import date, timedelta
from unittest.mock import patch

import pyotp
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.audit.services import verify_audit_chain
from apps.checklists.models import ChecklistItem, ChecklistType
from apps.configuration.models import Holiday
from apps.departments.models import Department
from apps.identity.models import OneTimeToken, Role, RoleCode, TokenPurpose, User
from apps.identity.services import create_one_time_token
from apps.interns.models import InternProfile, InternshipStatus
from apps.interns.services import sync_intern_lifecycle_statuses
from apps.requests.models import RequestStatus, RequestType
from apps.services.models import ServiceTeam
from apps.tasks.models import Task


def _sample_jpg() -> bytes:
    img = Image.new("RGB", (16, 16), color=(15, 29, 54))
    out = io.BytesIO()
    img.save(out, format="JPEG")
    return out.getvalue()


@pytest.mark.django_db
def test_e2e_complete_9_critical_journeys() -> None:
    """
    Parcours complet E2E des 9 scénarios critiques du cahier des charges (§10) :
    1. Arrivée stagiaire  2. Invitation & connexion  3. Absence  4. Traitement & décision
    5. Incident bloquant  6. Transmission service  7. Résolution & confirmation
    8. Sortie stagiaire & attestation  9. Désactivation J+30
    """
    om_role = Role.objects.get(code=RoleCode.OFFICE_MANAGER)
    admin_role = Role.objects.get(code=RoleCode.ADMIN)
    dept = Department.objects.create(code="IT", name="Informatique")

    User.objects.create_user(
        email="admin1@novatec.com",
        password="AdminStrongPassword!2026",
        role=admin_role,
        first_name="Marc",
        last_name="Admin1",
        force_password_change=False,
    )
    User.objects.create_user(
        email="admin2@novatec.com",
        password="AdminStrongPassword!2026",
        role=admin_role,
        first_name="Luc",
        last_name="Admin2",
        force_password_change=False,
    )
    om = User.objects.create_user(
        email="om@novatec.com",
        password="OmStrongPassword!2026",
        role=om_role,
        first_name="Eva",
        last_name="OM",
        force_password_change=False,
    )

    # Connexion OM avec enrôlement MFA TOTP obligatoire
    om_client = APIClient()
    login_om = om_client.post(
        "/api/v1/auth/login/",
        {"email": "om@novatec.com", "password": "OmStrongPassword!2026"},
        format="json",
    ).json()
    assert login_om["status"] == "mfa_setup_required"
    setup_data = om_client.post(
        "/api/v1/auth/mfa/setup/",
        {"challenge_token": login_om["challenge_token"]},
        format="json",
    ).json()
    totp_code = pyotp.TOTP(setup_data["secret"]).now()
    assert (
        om_client.post(
            "/api/v1/auth/mfa/setup/confirm/",
            {"challenge_token": login_om["challenge_token"], "code": totp_code},
            format="json",
        ).status_code
        == 200
    )

    # 1. Arrivée d'un stagiaire
    today = date.today()
    start_d = today
    end_d = today + timedelta(days=30)
    create_intern_res = om_client.post(
        "/api/v1/interns/",
        {
            "email": "awa.stagiaire@novatec.com",
            "first_name": "Awa",
            "last_name": "Koné",
            "department_id": str(dept.id),
            "school": "INP-HB",
            "field_of_study": "Génie Logiciel",
            "tutor_name": "Jean Marc",
            "start_date": start_d.isoformat(),
            "planned_end_date": end_d.isoformat(),
        },
        format="json",
    )
    assert create_intern_res.status_code == 201
    intern_id = create_intern_res.json()["id"]
    profile = InternProfile.objects.get(id=intern_id)

    # Cocher la checklist d'arrivée
    for item in ChecklistItem.objects.filter(intern_profile=profile, checklist_type=ChecklistType.ARRIVAL):
        assert (
            om_client.post(
                f"/api/v1/interns/{intern_id}/checklist/{item.id}/toggle/",
                {"is_completed": True},
                format="json",
            ).status_code
            == 200
        )

    # 2. Invitation et connexion du stagiaire
    assert OneTimeToken.objects.filter(user=profile.user, purpose=TokenPurpose.INVITATION).exists()
    raw_invite = create_one_time_token(user=profile.user, purpose=TokenPurpose.INVITATION)
    intern_client = APIClient()
    assert (
        intern_client.post(
            "/api/v1/auth/invitations/accept/",
            {"token": raw_invite, "new_password": "InternStrongPassword!2026"},
            format="json",
        ).status_code
        == 200
    )
    assert (
        intern_client.post(
            "/api/v1/auth/login/",
            {"email": "awa.stagiaire@novatec.com", "password": "InternStrongPassword!2026"},
            format="json",
        ).status_code
        == 200
    )

    # 3. Soumission d'une absence (avec jour férié exclu du décompte)
    abs_start = today + timedelta(days=3)
    abs_end = today + timedelta(days=5)
    Holiday.objects.create(date=abs_start, label="Férié test")
    absence_type = RequestType.objects.get(code="ABSENCE")

    abs_res = intern_client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence soutenance",
            "description": "Présentation projet",
            "data": {
                "start_date": abs_start.isoformat(),
                "end_date": abs_end.isoformat(),
                "reason": "Soutenance universitaire",
            },
        },
        format="json",
    )
    assert abs_res.status_code == 201
    abs_id = abs_res.json()["id"]
    assert intern_client.post(f"/api/v1/requests/{abs_id}/submit/").status_code == 200

    # 4. Traitement et décision par l'OM
    assert om_client.post(f"/api/v1/requests/{abs_id}/take-charge/").status_code == 200
    assert (
        om_client.post(
            f"/api/v1/requests/{abs_id}/transition/",
            {"to_status": RequestStatus.APPROVED},
            format="json",
        ).status_code
        == 200
    )

    # 5. Signalement d'un incident bloquant + photo JPG
    inc_type = RequestType.objects.get(code="INCIDENT_REPORT")
    inc_res = intern_client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(inc_type.id),
            "title": "Coupure Wi-Fi Open Space",
            "description": "Plus d'accès réseau",
            "data": {"category": "reseau_wifi", "location": "Open Space 2", "is_blocking": True},
        },
        format="json",
    )
    assert inc_res.status_code == 201
    inc_id = inc_res.json()["id"]
    assert inc_res.json()["priority"] == "HIGH"
    photo = SimpleUploadedFile("wifi.jpg", _sample_jpg(), content_type="image/jpeg")
    with patch("apps.attachments.services.upload_object"):
        assert intern_client.post(f"/api/v1/requests/{inc_id}/attachments/", {"file": photo}).status_code == 201
    assert intern_client.post(f"/api/v1/requests/{inc_id}/submit/").status_code == 200

    # 6. Transmission au service compétent (IT)
    it_service = ServiceTeam.objects.get(code="IT")
    assert om_client.post(f"/api/v1/requests/{inc_id}/take-charge/").status_code == 200
    assert (
        om_client.post(
            f"/api/v1/requests/{inc_id}/transmit/",
            {"service_team_id": str(it_service.id), "contact_name": "Support IT"},
            format="json",
        ).status_code
        == 200
    )

    # 7. Résolution par OM et confirmation par le stagiaire
    assert (
        om_client.post(
            f"/api/v1/requests/{inc_id}/transition/",
            {"to_status": RequestStatus.RESOLVED, "comment": "Routeur remplacé"},
            format="json",
        ).status_code
        == 200
    )
    confirm_res = intern_client.post(
        f"/api/v1/requests/{inc_id}/transition/",
        {"to_status": RequestStatus.CLOSED},
        format="json",
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == RequestStatus.CLOSED

    # 8. Sortie du stagiaire (checklist complète + tâche révocation + attestation)
    for item in ChecklistItem.objects.filter(intern_profile=profile, checklist_type=ChecklistType.EXIT):
        assert (
            om_client.post(
                f"/api/v1/interns/{intern_id}/checklist/{item.id}/toggle/",
                {"is_completed": True},
                format="json",
            ).status_code
            == 200
        )
    complete_res = om_client.post(f"/api/v1/interns/{intern_id}/complete/", {}, format="json")
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == InternshipStatus.COMPLETED
    assert Task.objects.filter(related_intern=profile, title__startswith="Révoquer les accès").exists()

    cert_res = om_client.post(f"/api/v1/interns/{intern_id}/issue-certificate/", {}, format="json")
    assert cert_res.status_code == 200
    assert cert_res.json()["certificate_issued_at"] is not None

    # Compte désormais en lecture seule : création d'une nouvelle demande refusée (403)
    assert (
        intern_client.post(
            "/api/v1/requests/",
            {
                "request_type_id": str(absence_type.id),
                "title": "Tentative lecture seule",
                "description": "Doit échouer",
                "data": {
                    "start_date": today.isoformat(),
                    "end_date": today.isoformat(),
                    "reason": "Test",
                },
            },
            format="json",
        ).status_code
        == 403
    )

    # 9. Désactivation automatique 30 jours après la fin effective sans suppression physique
    profile.refresh_from_db()
    sync_intern_lifecycle_statuses(reference_date=profile.effective_end_date + timedelta(days=30))
    profile.refresh_from_db()
    assert profile.user.is_active is False
    assert profile.deactivated_at is not None

    # Intégrité complète de la chaîne d'audit sur l'ensemble du parcours
    is_valid, count, broken_id = verify_audit_chain()
    assert is_valid is True
    assert count > 10
    assert broken_id is None
