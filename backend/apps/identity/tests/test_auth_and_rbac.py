from datetime import timedelta

import pyotp
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.identity.models import Role, RoleCode, TokenPurpose, User, UserSession
from apps.identity.services import create_one_time_token


@pytest.fixture
def roles(db) -> dict[str, Role]:
    return {
        RoleCode.INTERN: Role.objects.get(code=RoleCode.INTERN),
        RoleCode.OFFICE_MANAGER: Role.objects.get(code=RoleCode.OFFICE_MANAGER),
        RoleCode.ADMIN: Role.objects.get(code=RoleCode.ADMIN),
    }


@pytest.mark.django_db
def test_intern_login_sets_httponly_cookies_and_enforces_csrf(roles) -> None:
    User.objects.create_user(
        email="stagiaire1@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.INTERN],
        first_name="Awa",
        last_name="Koné",
        force_password_change=False,
    )

    client = APIClient(enforce_csrf_checks=True)
    res = client.post(
        "/api/v1/auth/login/",
        {"email": "stagiaire1@novatec.com", "password": "StrongPassword!1234"},
        format="json",
    )
    assert res.status_code == 200
    assert res.json()["status"] == "authenticated"
    assert "novatec_access" in res.cookies
    assert "novatec_refresh" in res.cookies
    assert res.cookies["novatec_access"]["httponly"] is True
    assert res.cookies["novatec_refresh"]["httponly"] is True

    # GET /me/ autorisé avec cookie
    me_res = client.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "stagiaire1@novatec.com"

    # POST logout sans X-CSRFToken refusé (403)
    logout_no_csrf = client.post("/api/v1/auth/logout/")
    assert logout_no_csrf.status_code == 403

    # POST logout avec X-CSRFToken accepté (200)
    csrf_token = client.cookies["csrftoken"].value
    logout_ok = client.post("/api/v1/auth/logout/", HTTP_X_CSRFTOKEN=csrf_token)
    assert logout_ok.status_code == 200


@pytest.mark.django_db
def test_progressive_lockout_after_5_failed_attempts(roles) -> None:
    User.objects.create_user(
        email="stagiaire2@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.INTERN],
        first_name="Koffi",
        last_name="Bamba",
        force_password_change=False,
    )
    client = APIClient()

    for _ in range(5):
        r = client.post(
            "/api/v1/auth/login/",
            {"email": "stagiaire2@novatec.com", "password": "WrongPassword!999"},
            format="json",
        )
        assert r.status_code == 401

    # 6e tentative même avec le bon mot de passe -> 423 Locked
    locked_res = client.post(
        "/api/v1/auth/login/",
        {"email": "stagiaire2@novatec.com", "password": "StrongPassword!1234"},
        format="json",
    )
    assert locked_res.status_code == 423


@pytest.mark.django_db
def test_mandatory_mfa_flow_for_office_manager(roles) -> None:
    User.objects.create_user(
        email="om1@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.OFFICE_MANAGER],
        first_name="Eva",
        last_name="Yao",
        force_password_change=False,
    )
    client = APIClient()

    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "om1@novatec.com", "password": "StrongPassword!1234"},
        format="json",
    )
    assert login_res.status_code == 200
    assert login_res.json()["status"] == "mfa_setup_required"
    assert "novatec_access" not in login_res.cookies

    setup_token = login_res.json()["challenge_token"]
    setup_res = client.post("/api/v1/auth/mfa/setup/", {"challenge_token": setup_token}, format="json")
    assert setup_res.status_code == 200
    secret = setup_res.json()["secret"]

    # Mauvais code refusé
    bad_confirm = client.post(
        "/api/v1/auth/mfa/setup/confirm/",
        {"challenge_token": setup_token, "code": "000000"},
        format="json",
    )
    assert bad_confirm.status_code == 401

    # Bon code TOTP valide et ouvre la session
    valid_code = pyotp.TOTP(secret).now()
    ok_confirm = client.post(
        "/api/v1/auth/mfa/setup/confirm/",
        {"challenge_token": setup_token, "code": valid_code},
        format="json",
    )
    assert ok_confirm.status_code == 200
    assert "novatec_access" in ok_confirm.cookies


@pytest.mark.django_db
def test_inactivity_timeout_and_refresh_replay_protection(roles) -> None:
    user = User.objects.create_user(
        email="stagiaire3@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.INTERN],
        first_name="Paul",
        last_name="Diallo",
        force_password_change=False,
    )
    client = APIClient()
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "stagiaire3@novatec.com", "password": "StrongPassword!1234"},
        format="json",
    )
    old_refresh = login_res.cookies["novatec_refresh"].value

    # Refresh rotatif valide
    refresh_res = client.post("/api/v1/auth/refresh/")
    assert refresh_res.status_code == 200

    # Rejeu de l'ancien refresh token -> révocation de toutes les sessions
    client.cookies["novatec_refresh"] = old_refresh
    replay_res = client.post("/api/v1/auth/refresh/")
    assert replay_res.status_code == 401
    assert UserSession.objects.filter(user=user, revoked_at__isnull=True).count() == 0

    # Nouvelle session puis simulation d'inactivité > 30 min
    client.post(
        "/api/v1/auth/login/",
        {"email": "stagiaire3@novatec.com", "password": "StrongPassword!1234"},
        format="json",
    )
    UserSession.objects.filter(user=user).update(last_activity_at=timezone.now() - timedelta(minutes=31))
    assert client.get("/api/v1/auth/me/").status_code == 401


@pytest.mark.django_db
def test_one_time_invitation_and_neutral_password_reset(roles) -> None:
    user = User.objects.create_user(
        email="invitee@novatec.com",
        password=None,
        role=roles[RoleCode.INTERN],
        first_name="Sara",
        last_name="Touré",
    )
    token = create_one_time_token(user=user, purpose=TokenPurpose.INVITATION)
    client = APIClient()

    # Mot de passe trop court (< 12 car.) refusé
    short_res = client.post(
        "/api/v1/auth/invitations/accept/",
        {"token": token, "new_password": "short"},
        format="json",
    )
    assert short_res.status_code == 400

    # Mot de passe conforme accepté une seule fois
    ok_res = client.post(
        "/api/v1/auth/invitations/accept/",
        {"token": token, "new_password": "ValidLongPassword!2026"},
        format="json",
    )
    assert ok_res.status_code == 200
    assert client.post(
        "/api/v1/auth/invitations/accept/",
        {"token": token, "new_password": "AnotherLongPassword!2026"},
        format="json",
    ).status_code == 400

    # Réponse strictement identique que l'email existe ou non
    r_exists = client.post("/api/v1/auth/password/reset-request/", {"email": "invitee@novatec.com"}, format="json")
    r_unknown = client.post("/api/v1/auth/password/reset-request/", {"email": "nobody@novatec.com"}, format="json")
    assert r_exists.status_code == 200
    assert r_unknown.status_code == 200
    assert r_exists.json() == r_unknown.json()


@pytest.mark.django_db
def test_rbac_and_rg05_admin_protections_negative_suite(roles) -> None:
    intern = User.objects.create_user(
        email="int@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.INTERN],
        first_name="I",
        last_name="Test",
        force_password_change=False,
    )
    om = User.objects.create_user(
        email="om@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.OFFICE_MANAGER],
        first_name="O",
        last_name="Test",
        force_password_change=False,
    )
    admin1 = User.objects.create_user(
        email="admin1@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.ADMIN],
        first_name="A1",
        last_name="Test",
        force_password_change=False,
    )
    admin2 = User.objects.create_user(
        email="admin2@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.ADMIN],
        first_name="A2",
        last_name="Test",
        force_password_change=False,
    )

    client = APIClient()

    # Anonyme, Stagiaire et OM refusés sur /admin/users/
    assert client.get("/api/v1/admin/users/").status_code == 401
    client.force_authenticate(user=intern)
    assert client.get("/api/v1/admin/users/").status_code == 403
    client.force_authenticate(user=om)
    assert client.get("/api/v1/admin/users/").status_code == 403

    # Admin ne peut pas modifier son propre rôle
    client.force_authenticate(user=admin1)
    self_role_res = client.patch(
        f"/api/v1/admin/users/{admin1.id}/",
        {"role_code": RoleCode.OFFICE_MANAGER},
        format="json",
    )
    assert self_role_res.status_code == 400

    # Admin1 ne peut pas désactiver ni rétrograder Admin2 s'il ne reste que 2 Admins actifs (RG-05)
    deact_res = client.post(f"/api/v1/admin/users/{admin2.id}/deactivate/")
    assert deact_res.status_code == 400

    demote_res = client.patch(
        f"/api/v1/admin/users/{admin2.id}/",
        {"role_code": RoleCode.OFFICE_MANAGER},
        format="json",
    )
    assert demote_res.status_code == 400

    # Avec un 3e Admin actif, la désactivation d'Admin2 devient autorisée
    admin3 = User.objects.create_user(
        email="admin3@novatec.com",
        password="StrongPassword!1234",
        role=roles[RoleCode.ADMIN],
        first_name="A3",
        last_name="Test",
        force_password_change=False,
    )
    assert admin3.is_active is True
    assert client.post(f"/api/v1/admin/users/{admin2.id}/deactivate/").status_code == 200
