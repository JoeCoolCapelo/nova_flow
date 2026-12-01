import io
from datetime import date, timedelta
from unittest.mock import patch

import pytest
from openpyxl import load_workbook
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.departments.models import Department
from apps.identity.models import Role, RoleCode, User
from apps.interns.services import create_intern_profile
from apps.reporting.exports import sanitize_spreadsheet_cell
from apps.requests.models import RequestType
from apps.requests.services import create_request
from apps.workflow.services import submit_request


def test_sanitize_spreadsheet_cell_neutralizes_formulas() -> None:
    assert sanitize_spreadsheet_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_spreadsheet_cell("+1+1") == "'+1+1"
    assert sanitize_spreadsheet_cell("-2+3") == "'-2+3"
    assert sanitize_spreadsheet_cell("@SUM(A1:A2)") == "'@SUM(A1:A2)"
    assert sanitize_spreadsheet_cell("  =1+1") == "'  =1+1"
    assert sanitize_spreadsheet_cell("Demande normale") == "Demande normale"


@pytest.fixture
def rep_env(db):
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
def test_reporting_isolation_draft_exclusion_recurring_and_exports(rep_env) -> None:
    p1 = rep_env["p1"]
    om = rep_env["om"]
    admin = rep_env["admin"]
    inc_type = RequestType.objects.get(code="INCIDENT_REPORT")

    # 1 brouillon (doit être exclu des KPI/exports RG-11)
    create_request(
        actor=p1.user,
        request_type=inc_type,
        title="Brouillon secret",
        description="Ne doit pas sortir",
        data={"category": "reseau_wifi", "location": "Salle A", "is_blocking": False},
    )

    # 2 incidents soumis au même lieu/catégorie pour tester le rapprochement récurrent + formule malveillante
    for idx in range(2):
        r = create_request(
            actor=p1.user,
            request_type=inc_type,
            title="=HYPERLINK(\"http://evil\",\"Panne\")" if idx == 0 else "Panne Wi-Fi répétée",
            description="Coupure",
            data={"category": "reseau_wifi", "location": "Open Space 2", "is_blocking": True},
        )
        submit_request(actor=p1.user, req=r)

    client = APIClient()

    # Stagiaire : accès dashboard personnel OK, accès KPI / exports / admin settings -> 403
    client.force_authenticate(user=p1.user)
    dash_intern = client.get("/api/v1/reporting/dashboard/")
    assert dash_intern.status_code == 200
    assert dash_intern.json()["counts"]["drafts"] == 1
    assert client.get("/api/v1/reporting/kpi/").status_code == 403
    assert client.get("/api/v1/reporting/exports/excel/").status_code == 403
    assert client.get("/api/v1/reporting/exports/pdf/").status_code == 403
    assert client.get("/api/v1/admin/holidays/").status_code == 403

    # OM : accès KPI OK (brouillon exclu -> total_requests == 2, recurring_incidents == 1)
    client.force_authenticate(user=om)
    kpi_res = client.get("/api/v1/reporting/kpi/")
    assert kpi_res.status_code == 200
    kpi = kpi_res.json()
    assert kpi["total_requests"] == 2
    assert len(kpi["recurring_incidents"]) == 1
    assert kpi["recurring_incidents"][0]["count"] == 2

    # Export Excel : formule neutralisée et audit enregistré
    xls_res = client.get("/api/v1/reporting/exports/excel/")
    assert xls_res.status_code == 200
    wb = load_workbook(io.BytesIO(xls_res.content))
    ws = wb.active
    titles = [ws.cell(row=r, column=3).value for r in range(2, ws.max_row + 1)]
    assert "'=HYPERLINK(\"http://evil\",\"Panne\")" in titles
    assert "Brouillon secret" not in titles
    assert AuditLog.objects.filter(action="REPORT_EXPORTED", actor_id=om.id).exists()

    # Export PDF (moteur WeasyPrint mocké si libs natives absentes hors Docker)
    with patch("apps.reporting.views.build_requests_pdf_bytes", return_value=(b"%PDF-1.4 mock", 2)):
        pdf_res = client.get("/api/v1/reporting/exports/pdf/")
        assert pdf_res.status_code == 200

    # Admin configuration endpoints : OM refusé (403), Admin autorisé (200/201)
    assert client.get("/api/v1/admin/settings/").status_code == 403
    client.force_authenticate(user=admin)
    assert client.post(
        "/api/v1/admin/holidays/",
        {"date": "2026-12-25", "label": "Noël", "is_recurring_annual": True},
        format="json",
    ).status_code == 201
    assert client.put(
        "/api/v1/admin/settings/",
        {"key": "intern_read_only_retention_days", "value": 30},
        format="json",
    ).status_code == 200
