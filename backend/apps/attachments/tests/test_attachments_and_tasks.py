import io
from datetime import date, timedelta
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.checklists.models import ChecklistItem, ChecklistType
from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, User
from apps.interns.services import create_intern_profile
from apps.requests.models import RequestType
from apps.tasks.models import Task


def _make_jpeg_with_exif() -> bytes:
    img = Image.new("RGB", (20, 20), color=(10, 80, 160))
    exif = Image.Exif()
    exif[0x010F] = "FakeCameraGPS"
    out = io.BytesIO()
    img.save(out, format="JPEG", exif=exif)
    return out.getvalue()


@pytest.fixture
def att_env(db):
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
    p2, _ = create_intern_profile(
        actor=om,
        email="s2@novatec.com",
        first_name="Ali",
        last_name="Bamba",
        phone="",
        department=dept,
        school="INP",
        field_of_study="IT",
        tutor_name="T",
        start_date=today - timedelta(days=5),
        planned_end_date=today + timedelta(days=30),
    )
    for u in (p1.user, p2.user):
        u.force_password_change = False
        u.save(update_fields=["force_password_change"])
    return {"om": om, "admin": admin, "p1": p1, "p2": p2}


@pytest.mark.django_db
def test_attachment_security_exif_strip_idor_and_rg31_rg38(att_env) -> None:
    p1 = att_env["p1"]
    p2 = att_env["p2"]
    incident_type = RequestType.objects.get(code="INCIDENT_REPORT")
    reimb_type = RequestType.objects.get(code="EXPENSE_REIMBURSEMENT")

    client = APIClient()
    client.force_authenticate(user=p1.user)

    inc = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(incident_type.id),
            "title": "Écran cassé",
            "description": "Fissure",
            "data": {"category": "ordinateur", "location": "Salle 1", "is_blocking": True},
        },
        format="json",
    ).json()

    # PDF refusé sur un incident (RG-38 : photos uniquement)
    pdf_file = SimpleUploadedFile("doc.pdf", b"%PDF-1.4 dummy content", content_type="application/pdf")
    assert client.post(f"/api/v1/requests/{inc['id']}/attachments/", {"file": pdf_file}).status_code == 400

    # Faux JPEG (HTML déguisé) refusé via vérification signature réelle
    fake_jpg = SimpleUploadedFile("xss.jpg", b"<html><script>alert(1)</script></html>", content_type="image/jpeg")
    assert client.post(f"/api/v1/requests/{inc['id']}/attachments/", {"file": fake_jpg}).status_code == 400

    # Vrai JPEG avec EXIF -> EXIF supprimé et uploadé dans S3 mocké
    jpg_bytes = _make_jpeg_with_exif()
    valid_jpg = SimpleUploadedFile("photo.jpg", jpg_bytes, content_type="image/jpeg")
    with patch("apps.attachments.services.upload_object") as mock_upload:
        up_res = client.post(f"/api/v1/requests/{inc['id']}/attachments/", {"file": valid_jpg})
        assert up_res.status_code == 201
        att_data = up_res.json()
        assert att_data["exif_stripped"] is True
        stored_bytes = mock_upload.call_args.kwargs["content"]
        with Image.open(io.BytesIO(stored_bytes)) as clean_img:
            assert len(clean_img.getexif()) == 0

    # IDOR : p2 ne peut pas télécharger la pièce jointe de p1
    client.force_authenticate(user=p2.user)
    assert client.get(f"/api/v1/attachments/{att_data['id']}/download/").status_code == 403

    # p1 obtient une URL signée et la consultation est journalisée en audit
    client.force_authenticate(user=p1.user)
    with patch("apps.attachments.services.generate_presigned_download_url", return_value="https://s3.local/signed"):
        dl_res = client.get(f"/api/v1/attachments/{att_data['id']}/download/")
        assert dl_res.status_code == 200
        assert dl_res.json()["expires_in_seconds"] == 300
    assert AuditLog.objects.filter(action="ATTACHMENT_ACCESSED", entity_id=att_data["id"]).exists()

    # RG-31 : Remboursement refusé à la soumission sans justificatif, accepté après upload PDF
    reimb = client.post(
        "/api/v1/requests/",
        {
            "request_type_id": str(reimb_type.id),
            "title": "Remboursement taxi",
            "description": "Course client",
            "data": {
                "amount": 5000,
                "currency": "XOF",
                "category": "Transport",
                "expense_date": date.today().isoformat(),
            },
        },
        format="json",
    ).json()
    assert client.post(f"/api/v1/requests/{reimb['id']}/submit/").status_code == 400

    valid_pdf = SimpleUploadedFile("recu.pdf", b"%PDF-1.4 valid receipt", content_type="application/pdf")
    with patch("apps.attachments.services.upload_object"):
        assert client.post(f"/api/v1/requests/{reimb['id']}/attachments/", {"file": valid_pdf}).status_code == 201
    assert client.post(f"/api/v1/requests/{reimb['id']}/submit/").status_code == 200


@pytest.mark.django_db
def test_tasks_permissions_and_auto_revocation_task_rg07(att_env) -> None:
    om = att_env["om"]
    admin = att_env["admin"]
    p1 = att_env["p1"]

    client = APIClient()
    # Stagiaire -> 403 sur /tasks/
    client.force_authenticate(user=p1.user)
    assert client.get("/api/v1/tasks/").status_code == 403

    # Admin -> lecture seule (GET 200, POST 403)
    client.force_authenticate(user=admin)
    assert client.get("/api/v1/tasks/").status_code == 200
    assert client.post("/api/v1/tasks/", {"title": "Test"}, format="json").status_code == 403

    # OM -> CRUD + soft-delete
    client.force_authenticate(user=om)
    created = client.post("/api/v1/tasks/", {"title": "Appeler école"}, format="json")
    assert created.status_code == 201
    task_id = created.json()["id"]
    assert client.delete(f"/api/v1/tasks/{task_id}/").status_code == 204
    assert Task.objects.get(id=task_id).is_deleted is True

    # RG-07 : Clôture stage génère automatiquement une tâche de révocation d'accès
    for item in ChecklistItem.objects.filter(intern_profile=p1, checklist_type=ChecklistType.EXIT):
        client.post(f"/api/v1/interns/{p1.id}/checklist/{item.id}/toggle/", {"is_completed": True}, format="json")
    assert client.post(f"/api/v1/interns/{p1.id}/complete/", {}, format="json").status_code == 200
    assert Task.objects.filter(related_intern=p1, title__startswith="Révoquer les accès").exists()
