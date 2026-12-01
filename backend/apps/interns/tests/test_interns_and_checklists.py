from datetime import date, timedelta

import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.checklists.models import ChecklistItem, ChecklistType
from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, User
from apps.interns.models import InternProfile, InternshipStatus
from apps.interns.services import sync_intern_lifecycle_statuses


@pytest.fixture
def setup_actors(db):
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
    return {"om": om, "admin": admin, "dept": dept}


@pytest.mark.django_db
def test_intern_creation_creates_account_and_default_checklists(setup_actors) -> None:
    om = setup_actors["om"]
    dept = setup_actors["dept"]
    client = APIClient()
    client.force_authenticate(user=om)

    today = date.today()
    res = client.post(
        "/api/v1/interns/",
        {
            "email": "nouveau.stagiaire@novatec.com",
            "first_name": "Koffi",
            "last_name": "Mensah",
            "phone": "+22501020304",
            "department_id": str(dept.id),
            "school": "INP-HB",
            "field_of_study": "Génie Logiciel",
            "tutor_name": "Jean Dupont",
            "start_date": today.isoformat(),
            "planned_end_date": (today + timedelta(days=90)).isoformat(),
        },
        format="json",
    )
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == InternshipStatus.ACTIVE

    profile = InternProfile.objects.get(id=data["id"])
    assert profile.user.role.code == RoleCode.INTERN
    assert profile.user.force_password_change is True
    assert ChecklistItem.objects.filter(intern_profile=profile, checklist_type=ChecklistType.ARRIVAL).count() == 4
    assert ChecklistItem.objects.filter(intern_profile=profile, checklist_type=ChecklistType.EXIT).count() == 4

    # Doublon email refusé (RG-01)
    dup = client.post(
        "/api/v1/interns/",
        {
            "email": "nouveau.stagiaire@novatec.com",
            "first_name": "Autre",
            "last_name": "Personne",
            "department_id": str(dept.id),
            "school": "ESATIC",
            "field_of_study": "Réseau",
            "tutor_name": "Jean Dupont",
            "start_date": today.isoformat(),
            "planned_end_date": (today + timedelta(days=60)).isoformat(),
        },
        format="json",
    )
    assert dup.status_code == 400


@pytest.mark.django_db
def test_intern_isolation_rg02_and_dates_reason_rg04(setup_actors) -> None:
    om = setup_actors["om"]
    dept = setup_actors["dept"]
    client = APIClient()
    client.force_authenticate(user=om)

    today = date.today()
    r1 = client.post(
        "/api/v1/interns/",
        {
            "email": "s1@novatec.com",
            "first_name": "S1",
            "last_name": "Un",
            "department_id": str(dept.id),
            "school": "INP",
            "field_of_study": "IT",
            "tutor_name": "T1",
            "start_date": today.isoformat(),
            "planned_end_date": (today + timedelta(days=30)).isoformat(),
        },
        format="json",
    )
    r2 = client.post(
        "/api/v1/interns/",
        {
            "email": "s2@novatec.com",
            "first_name": "S2",
            "last_name": "Deux",
            "department_id": str(dept.id),
            "school": "INP",
            "field_of_study": "IT",
            "tutor_name": "T2",
            "start_date": today.isoformat(),
            "planned_end_date": (today + timedelta(days=30)).isoformat(),
        },
        format="json",
    )
    p1 = InternProfile.objects.get(id=r1.json()["id"])
    p2 = InternProfile.objects.get(id=r2.json()["id"])
    p1.user.force_password_change = False
    p1.user.save(update_fields=["force_password_change"])

    # Modification dates sans motif refusée (RG-04)
    bad_dates = client.post(
        f"/api/v1/interns/{p1.id}/extend-or-terminate/",
        {"planned_end_date": (today + timedelta(days=60)).isoformat(), "reason": ""},
        format="json",
    )
    assert bad_dates.status_code == 400

    ok_dates = client.post(
        f"/api/v1/interns/{p1.id}/extend-or-terminate/",
        {"planned_end_date": (today + timedelta(days=60)).isoformat(), "reason": "Prolongation projet"},
        format="json",
    )
    assert ok_dates.status_code == 200

    # Stagiaire 1 ne voit que sa fiche et sa checklist (RG-02)
    client.force_authenticate(user=p1.user)
    assert client.get("/api/v1/interns/me/").status_code == 200
    assert client.get("/api/v1/interns/").status_code == 403
    assert client.get(f"/api/v1/interns/{p1.id}/checklist/").status_code == 200
    assert client.get(f"/api/v1/interns/{p2.id}/checklist/").status_code == 403


@pytest.mark.django_db
def test_exit_checklist_blocks_completion_and_certificate_rg06_rg07(setup_actors) -> None:
    om = setup_actors["om"]
    admin = setup_actors["admin"]
    dept = setup_actors["dept"]
    client = APIClient()
    client.force_authenticate(user=om)

    today = date.today()
    r = client.post(
        "/api/v1/interns/",
        {
            "email": "sortant@novatec.com",
            "first_name": "Sortant",
            "last_name": "Test",
            "department_id": str(dept.id),
            "school": "ESATIC",
            "field_of_study": "Data",
            "tutor_name": "Tuteur",
            "start_date": (today - timedelta(days=60)).isoformat(),
            "planned_end_date": today.isoformat(),
        },
        format="json",
    )
    intern_id = r.json()["id"]

    # Clôture refusée tant que checklist sortie incomplète (RG-06)
    assert client.post(f"/api/v1/interns/{intern_id}/complete/", {}, format="json").status_code == 400

    # Attestation refusée tant que stage non terminé (RG-07)
    assert client.post(f"/api/v1/interns/{intern_id}/issue-certificate/", {}, format="json").status_code == 400

    # Compléter tous les points de sortie
    exit_items = ChecklistItem.objects.filter(intern_profile_id=intern_id, checklist_type=ChecklistType.EXIT)
    for item in exit_items:
        toggle_res = client.post(
            f"/api/v1/interns/{intern_id}/checklist/{item.id}/toggle/",
            {"is_completed": True},
            format="json",
        )
        assert toggle_res.status_code == 200

    # Clôture et émission attestation désormais autorisées
    complete_res = client.post(f"/api/v1/interns/{intern_id}/complete/", {}, format="json")
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == InternshipStatus.COMPLETED

    cert_res = client.post(f"/api/v1/interns/{intern_id}/issue-certificate/", {}, format="json")
    assert cert_res.status_code == 200
    assert cert_res.json()["certificate_issued_at"] is not None

    # Dérogation Admin motivée sur un autre stagiaire incomplet est tracée en audit
    r2 = client.post(
        "/api/v1/interns/",
        {
            "email": "derog@novatec.com",
            "first_name": "Derog",
            "last_name": "Test",
            "department_id": str(dept.id),
            "school": "ESATIC",
            "field_of_study": "Data",
            "tutor_name": "Tuteur",
            "start_date": (today - timedelta(days=60)).isoformat(),
            "planned_end_date": today.isoformat(),
        },
        format="json",
    )
    intern2_id = r2.json()["id"]
    client.force_authenticate(user=admin)
    override_res = client.post(
        f"/api/v1/interns/{intern2_id}/complete/",
        {"admin_override_reason": "Départ urgence validé direction"},
        format="json",
    )
    assert override_res.status_code == 200
    assert AuditLog.objects.filter(action="INTERN_COMPLETE_ADMIN_OVERRIDE", entity_id=intern2_id).exists()


@pytest.mark.django_db
def test_intern_lifecycle_read_only_and_deactivation_rg03(setup_actors) -> None:
    om = setup_actors["om"]
    dept = setup_actors["dept"]
    client = APIClient()
    client.force_authenticate(user=om)

    today = date.today()
    r = client.post(
        "/api/v1/interns/",
        {
            "email": "cycle@novatec.com",
            "first_name": "Cycle",
            "last_name": "Vie",
            "department_id": str(dept.id),
            "school": "INP",
            "field_of_study": "IT",
            "tutor_name": "T",
            "start_date": (today + timedelta(days=5)).isoformat(),
            "planned_end_date": (today + timedelta(days=35)).isoformat(),
        },
        format="json",
    )
    profile = InternProfile.objects.get(id=r.json()["id"])
    assert profile.status == InternshipStatus.UPCOMING

    # À J+5 -> ACTIVE
    sync_intern_lifecycle_statuses(reference_date=today + timedelta(days=5))
    profile.refresh_from_db()
    assert profile.status == InternshipStatus.ACTIVE
    assert profile.user.is_read_only is False

    # À J+36 (lendemain fin) -> lecture seule, toujours actif
    sync_intern_lifecycle_statuses(reference_date=today + timedelta(days=36))
    profile.refresh_from_db()
    assert profile.user.is_read_only is True
    assert profile.user.is_active is True

    # À J+65 (30 jours après fin) -> compte désactivé sans suppression physique
    sync_intern_lifecycle_statuses(reference_date=today + timedelta(days=65))
    profile.refresh_from_db()
    assert profile.user.is_active is False
    assert profile.deactivated_at is not None
