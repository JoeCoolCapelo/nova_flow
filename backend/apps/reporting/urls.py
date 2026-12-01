from django.urls import path

from apps.reporting.views import DashboardView, ExportExcelView, ExportPdfView, KpiReportView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="reporting-dashboard"),
    path("kpi/", KpiReportView.as_view(), name="reporting-kpi"),
    path("exports/excel/", ExportExcelView.as_view(), name="reporting-export-excel"),
    path("exports/pdf/", ExportPdfView.as_view(), name="reporting-export-pdf"),
]
