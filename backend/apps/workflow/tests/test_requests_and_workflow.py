from datetime import date, timedelta

import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.checklists.models import ChecklistItem, ChecklistType
from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, User
from apps.interns.services import create_intern_profile
from apps.requests.models import Comment, RequestPriority, RequestStatus, RequestType
from apps.services.models import ServiceTeam
from apps.workflow.models import RequestStatusHistory


@pytest.fixture
def env_data(db):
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
        email="stag1@novatec.com",
        first_name="Awa",
        last_name="Koné",
        phone="",
        department=dept,
        school="INP",
        field_of_study="Info",
        tutor_name="Tuteur",
        start_date=today - timedelta(days=10),
        planned_end_date=today + timedelta(days=60),
    )
    p2, _ = create_intern_profile(
        actor=om,
        email="stag2@novatec.com",
        first_name="Ali",
        last_name="Diallo",
        phone="",
        department=dept,
        school="ESATIC",
        field_of_study="Réseau",
        tutor_name="Tuteur",
        start_date=today - timedelta(days=10),
        planned_end_date=today + timedelta(days=60),
    )
    p1.user.force_password_change = False
    p1.user.save(update_fields=["force_password_change"])
    p2.user.force_password_change = False
    p2.user.save(update_fields=["force_password_change"])

    return {"om": om, "admin": admin, "dept": dept, "p1": p1, "p2": p2}


@pytest.mark.django_db
def test_jsonb_strict_validation_and_sequential_refs_rg10(env_data) -> None:
    p1 = env_data["p1"]
    absence_type = RequestType.objects.get(code="ABSENCE")
    client = APIClient()
    client.force_authenticate(user=p1.user)

    # Champ inconnu rejeté (additionalProperties=False)
    bad = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence",
            "description": "Test",
            "data": {
                "start_date": (date.today() + timedelta(days=2)).isoformat(),
                "end_date": (date.today() + timedelta(days=3)).isoformat(),
                "reason": "Raison valable",
                "injected_field": "hack",
            },
        },
        format="json",
    )
    assert bad.status_code == 400

    r1 = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence 1",
            "description": "Examen",
            "data": {
                "start_date": (date.today() + timedelta(days=2)).isoformat(),
                "end_date": (date.today() + timedelta(days=3)).isoformat(),
                "reason": "Examen universitaire",
            },
        },
        format="json",
    )
    assert r1.status_code == 201
    ref1 = r1.json()["reference_number"]
    id1 = r1.json()["id"]

    # Suppression du brouillon 1 : le numéro ne doit jamais être réutilisé (RG-10)
    assert client.delete(f"/api/v1/requests/{id1}/").status_code == 204

    r2 = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence 2",
            "description": "Rendez-vous",
            "data": {
                "start_date": (date.today() + timedelta(days=5)).isoformat(),
                "end_date": (date.today() + timedelta(days=5)).isoformat(),
                "reason": "Démarche administrative",
            },
        },
        format="json",
    )
    assert r2.status_code == 201
    ref2 = r2.json()["reference_number"]
    assert ref1 != ref2
    assert int(ref2.split("-")[-1]) == int(ref1.split("-")[-1]) + 1


@pytest.mark.django_db
def test_absence_rules_rg30_overlap_and_stage_bounds(env_data) -> None:
    p1 = env_data["p1"]
    om = env_data["om"]
    absence_type = RequestType.objects.get(code="ABSENCE")
    client = APIClient()
    client.force_authenticate(user=p1.user)

    # Hors période de stage refusé
    out_of_bounds = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence hors stage",
            "description": "Test",
            "data": {
                "start_date": (p1.planned_end_date + timedelta(days=1)).isoformat(),
                "end_date": (p1.planned_end_date + timedelta(days=2)).isoformat(),
                "reason": "Hors stage",
            },
        },
        format="json",
    )
    assert out_of_bounds.status_code == 400

    # Rétroactive > 3 jours refusée
    old_retro = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence rétroactive",
            "description": "Test",
            "data": {
                "start_date": (date.today() - timedelta(days=4)).isoformat(),
                "end_date": (date.today() - timedelta(days=4)).isoformat(),
                "reason": "Oubli",
            },
        },
        format="json",
    )
    assert old_retro.status_code == 400

    # Création, soumission et approbation d'une absence valide
    d_start = date.today() + timedelta(days=7)
    d_end = d_start + timedelta(days=2)
    r = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence valide",
            "description": "Soutenance",
            "data": {
                "start_date": d_start.isoformat(),
                "end_date": d_end.isoformat(),
                "reason": "Soutenance école",
            },
        },
        format="json",
    )
    req_id = r.json()["id"]
    assert client.post(f"/api/v1/requests/{req_id}/submit/").status_code == 200

    client.force_authenticate(user=om)
    assert client.post(f"/api/v1/requests/{req_id}/take-charge/").status_code == 200
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/transition/",
            {"to_status": RequestStatus.APPROVED},
            format="json",
        ).status_code
        == 200
    )

    # Chevauchement refusé (RG-30)
    client.force_authenticate(user=p1.user)
    overlap = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(absence_type.id),
            "title": "Absence chevauchante",
            "description": "Conflit",
            "data": {
                "start_date": (d_start + timedelta(days=1)).isoformat(),
                "end_date": (d_end + timedelta(days=1)).isoformat(),
                "reason": "Conflit",
            },
        },
        format="json",
    )
    assert overlap.status_code == 400


@pytest.mark.django_db
def test_workflow_isolation_rg12_rg13_rg14_rg20_and_admin_override(env_data) -> None:
    p1 = env_data["p1"]
    p2 = env_data["p2"]
    om = env_data["om"]
    admin = env_data["admin"]
    doc_type = RequestType.objects.get(code="ADMIN_DOCUMENT")

    client = APIClient()
    client.force_authenticate(user=p1.user)

    res = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(doc_type.id),
            "title": "Attestation présence",
            "description": "Pour mon école",
            "data": {"document_type": "attestation", "reason": "Dossier scolaire"},
        },
        format="json",
    )
    req_id = res.json()["id"]

    # Brouillon invisible à p2 et même à l'OM (RG-11 / RG-02)
    client.force_authenticate(user=p2.user)
    assert client.get(f"/api/v1/requests/{req_id}/").status_code == 403
    client.force_authenticate(user=om)
    assert client.get(f"/api/v1/requests/{req_id}/").status_code == 403

    # Soumission par p1
    client.force_authenticate(user=p1.user)
    assert client.post(f"/api/v1/requests/{req_id}/submit/").status_code == 200

    # Contenu figé après soumission (RG-12)
    assert client.patch(f"/api/v1/requests/{req_id}/", {"title": "Hack"}, format="json").status_code == 400

    # Un stagiaire ne peut jamais prendre en charge ou approuver sa propre demande (RG-13)
    assert client.post(f"/api/v1/requests/{req_id}/take-charge/").status_code == 403
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/transition/",
            {"to_status": RequestStatus.APPROVED},
            format="json",
        ).status_code
        == 403
    )

    # OM prend en charge, ajoute une note interne, puis demande une info (commentaire obligatoire RG-16)
    client.force_authenticate(user=om)
    assert client.post(f"/api/v1/requests/{req_id}/take-charge/").status_code == 200
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/comments/",
            {"body": "Note privée OM", "is_internal": True},
            format="json",
        ).status_code
        == 201
    )
    # Demande d'info sans commentaire refusée (RG-16)
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/transition/",
            {"to_status": RequestStatus.INFO_REQUESTED, "comment": ""},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/transition/",
            {"to_status": RequestStatus.INFO_REQUESTED, "comment": "Précisez la date souhaitée"},
            format="json",
        ).status_code
        == 200
    )

    # Stagiaire voit le commentaire public mais PAS la note interne (RG-20)
    client.force_authenticate(user=p1.user)
    comments = client.get(f"/api/v1/requests/{req_id}/comments/").json()
    assert all(c["is_internal"] is False for c in comments)

    # Stagiaire ne peut pas poster de note interne (RG-20)
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/comments/",
            {"body": "Tentative note", "is_internal": True},
            format="json",
        ).status_code
        == 403
    )

    # En INFO_REQUESTED, le stagiaire peut modifier le contenu (diff tracé dans l'historique RG-12) puis resoumettre
    assert (
        client.patch(
            f"/api/v1/requests/{req_id}/",
            {"title": "Attestation présence urgente"},
            format="json",
        ).status_code
        == 200
    )
    assert RequestStatusHistory.objects.filter(request_id=req_id, payload_diff__isnull=False).exists()
    assert client.post(f"/api/v1/requests/{req_id}/submit/").status_code == 200

    # L'Admin sans dérogation ne peut pas traiter directement une demande stagiaire (RG-13/RG-14)
    client.force_authenticate(user=admin)
    assert client.post(f"/api/v1/requests/{req_id}/take-charge/").status_code == 403

    # Mais l'Admin peut intervenir par dérogation motivée (reprise puis approbation), tracée en audit
    override_take = client.post(
        f"/api/v1/requests/{req_id}/override/",
        {"to_status": RequestStatus.IN_PROGRESS, "reason": "OM en congé maladie"},
        format="json",
    )
    assert override_take.status_code == 200
    override = client.post(
        f"/api/v1/requests/{req_id}/override/",
        {"to_status": RequestStatus.APPROVED, "reason": "OM en congé maladie"},
        format="json",
    )
    assert override.status_code == 200
    assert override.json()["status"] == RequestStatus.APPROVED
    assert AuditLog.objects.filter(action="ADMIN_REQUEST_OVERRIDE", entity_id=req_id).exists()

    # Demande créée par l'OM -> routée vers Admin, l'OM ne peut pas la prendre en charge (RG-13)
    client.force_authenticate(user=om)
    om_req = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(doc_type.id),
            "title": "Demande OM",
            "description": "Besoin admin",
            "data": {"document_type": "autre", "reason": "Besoin administratif"},
        },
        format="json",
    ).json()
    assert client.post(f"/api/v1/requests/{om_req['id']}/submit/").status_code == 200
    assert client.post(f"/api/v1/requests/{om_req['id']}/take-charge/").status_code == 403

    client.force_authenticate(user=admin)
    assert client.post(f"/api/v1/requests/{om_req['id']}/take-charge/").status_code == 200

    # Immutabilité des commentaires (RG-20)
    c = Comment.objects.first()
    c.body = "Modifié"
    with pytest.raises(PermissionError):
        c.save()


@pytest.mark.django_db
def test_incident_circuit_blocking_priority_and_hardware_return_rg33_rg35_rg37(env_data) -> None:
    p1 = env_data["p1"]
    om = env_data["om"]
    incident_type = RequestType.objects.get(code="INCIDENT_REPORT")
    hw_type = RequestType.objects.get(code="HARDWARE")
    it_service = ServiceTeam.objects.get(code="IT")

    client = APIClient()
    client.force_authenticate(user=p1.user)

    # Incident bloquant -> priorité haute automatique (RG-35)
    inc = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(incident_type.id),
            "title": "PC ne démarre plus",
            "description": "Écran noir",
            "priority": RequestPriority.NORMAL,
            "data": {"category": "ordinateur", "location": "Bureau 204", "is_blocking": True},
        },
        format="json",
    ).json()
    assert inc["priority"] == RequestPriority.HIGH
    assert client.post(f"/api/v1/requests/{inc['id']}/submit/").status_code == 200

    # OM prend en charge et transmet à IT (RG-36)
    client.force_authenticate(user=om)
    assert client.post(f"/api/v1/requests/{inc['id']}/take-charge/").status_code == 200
    tx = client.post(
        f"/api/v1/requests/{inc['id']}/transmit/",
        {"service_team_id": str(it_service.id), "contact_name": "Kouadio IT"},
        format="json",
    )
    assert tx.status_code == 200
    assert tx.json()["request"]["status"] == RequestStatus.TRANSMITTED

    # Résolution exige commentaire (RG-37)
    assert (
        client.post(
            f"/api/v1/requests/{inc['id']}/transition/",
            {"to_status": RequestStatus.RESOLVED, "comment": ""},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/v1/requests/{inc['id']}/transition/",
            {"to_status": RequestStatus.RESOLVED, "comment": "Alimentation remplacée"},
            format="json",
        ).status_code
        == 200
    )

    # Stagiaire confirme la résolution -> Clôturée
    client.force_authenticate(user=p1.user)
    assert (
        client.post(
            f"/api/v1/requests/{inc['id']}/transition/",
            {"to_status": RequestStatus.CLOSED},
            format="json",
        ).status_code
        == 200
    )

    # RG-33 + RG-06 : Un matériel prêté non restitué bloque la clôture du stage
    hw = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(hw_type.id),
            "title": "Prêt ordinateur portable",
            "description": "Poste dev",
            "data": {
                "equipment_type": "Laptop",
                "quantity": 1,
                "reason": "Développement",
                "loan_duration_days": 60,
            },
        },
        format="json",
    ).json()
    assert client.post(f"/api/v1/requests/{hw['id']}/submit/").status_code == 200

    client.force_authenticate(user=om)
    assert client.post(f"/api/v1/requests/{hw['id']}/take-charge/").status_code == 200
    assert (
        client.post(
            f"/api/v1/requests/{hw['id']}/transition/",
            {"to_status": RequestStatus.APPROVED},
            format="json",
        ).status_code
        == 200
    )

    # Compléter tous les items de checklist sortie
    for item in ChecklistItem.objects.filter(intern_profile=p1, checklist_type=ChecklistType.EXIT):
        client.post(f"/api/v1/interns/{p1.id}/checklist/{item.id}/toggle/", {"is_completed": True}, format="json")

    # Bloqué car matériel non restitué (RG-33)
    blocked = client.post(f"/api/v1/interns/{p1.id}/complete/", {}, format="json")
    assert blocked.status_code == 400

    # Marquer matériel restitué -> clôture stage débloquée
    assert client.patch(f"/api/v1/requests/{hw['id']}/asset-return/").status_code == 200
    assert client.post(f"/api/v1/interns/{p1.id}/complete/", {}, format="json").status_code == 200
