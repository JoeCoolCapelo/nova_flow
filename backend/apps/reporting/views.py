from datetime import date

from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.identity.models import RoleCode
from apps.identity.permissions import IsOfficeManagerOrAdmin, IsPasswordChangeCompleted
from apps.identity.services import BusinessRuleError, get_client_ip
from apps.reporting.exports import build_requests_excel_bytes, build_requests_pdf_bytes
from apps.reporting.selectors import (
    get_filtered_non_draft_requests,
    get_intern_dashboard_data,
    get_kpi_report_data,
    get_management_dashboard_data,
)


def _parse_iso_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise BusinessRuleError({"date": f"Format de date invalide : {raw}"}) from exc


class DashboardView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request) -> Response:
        if request.user.role.code == RoleCode.INTERN:
            return Response(get_intern_dashboard_data(request.user), status=status.HTTP_200_OK)
        return Response(get_management_dashboard_data(), status=status.HTTP_200_OK)


class KpiReportView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def get(self, request: Request) -> Response:
        date_from = _parse_iso_date(request.query_params.get("date_from"))
        date_to = _parse_iso_date(request.query_params.get("date_to"))
        department_id = request.query_params.get("department")
        data = get_kpi_report_data(
            date_from=date_from,
            date_to=date_to,
            department_id=department_id,
        )
        return Response(data, status=status.HTTP_200_OK)


class ExportExcelView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def get(self, request: Request) -> HttpResponse:
        date_from = _parse_iso_date(request.query_params.get("date_from"))
        date_to = _parse_iso_date(request.query_params.get("date_to"))
        department_id = request.query_params.get("department")
        req_status = request.query_params.get("status")

        qs = get_filtered_non_draft_requests(
            date_from=date_from,
            date_to=date_to,
            department_id=department_id,
            status=req_status,
        )
        content, row_count = build_requests_excel_bytes(qs)
        record_audit_event(
            action="REPORT_EXPORTED",
            entity_type="Report",
            actor_id=request.user.id,
            actor_role=request.user.role.code,
            new_values={"format": "xlsx", "row_count": row_count},
            ip_address=get_client_ip(request),
        )
        response = HttpResponse(
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="novatec_flow_demandes.xlsx"'
        return response


class ExportPdfView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def get(self, request: Request) -> HttpResponse:
        date_from = _parse_iso_date(request.query_params.get("date_from"))
        date_to = _parse_iso_date(request.query_params.get("date_to"))
        department_id = request.query_params.get("department")
        req_status = request.query_params.get("status")

        qs = get_filtered_non_draft_requests(
            date_from=date_from,
            date_to=date_to,
            department_id=department_id,
            status=req_status,
        )
        content, row_count = build_requests_pdf_bytes(qs)
        record_audit_event(
            action="REPORT_EXPORTED",
            entity_type="Report",
            actor_id=request.user.id,
            actor_role=request.user.role.code,
            new_values={"format": "pdf", "row_count": row_count},
            ip_address=get_client_ip(request),
        )
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="novatec_flow_demandes.pdf"'
        return response
