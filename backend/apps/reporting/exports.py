import io
from html import escape
from typing import Any

from django.db.models import QuerySet
from openpyxl import Workbook
from openpyxl.styles import Font

from apps.requests.models import Request

DANGEROUS_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
MAX_EXPORT_ROWS = 5000


def sanitize_spreadsheet_cell(value: Any) -> Any:
    """Neutralise l'injection de formules Excel/CSV (=, +, -, @) (§6.E / §9.3)."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return value
    text = str(value)
    stripped = text.lstrip()
    if stripped.startswith(DANGEROUS_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def build_requests_excel_bytes(queryset: QuerySet[Request]) -> tuple[bytes, int]:
    wb = Workbook()
    ws = wb.active
    ws.title = "Demandes NOVATEC FLOW"

    headers = [
        "Référence",
        "Type",
        "Titre",
        "Demandeur",
        "Département",
        "Priorité",
        "Statut",
        "Paiement",
        "Date soumission",
        "Date décision",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    rows = list(queryset[:MAX_EXPORT_ROWS])
    for req in rows:
        ws.append(
            [
                sanitize_spreadsheet_cell(req.reference_number),
                sanitize_spreadsheet_cell(req.request_type.name),
                sanitize_spreadsheet_cell(req.title),
                sanitize_spreadsheet_cell(req.requester.full_name),
                sanitize_spreadsheet_cell(req.department.name if req.department else ""),
                sanitize_spreadsheet_cell(req.get_priority_display()),
                sanitize_spreadsheet_cell(req.get_status_display()),
                sanitize_spreadsheet_cell(req.get_payment_status_display()),
                req.submitted_at.strftime("%Y-%m-%d %H:%M") if req.submitted_at else "",
                req.decision_at.strftime("%Y-%m-%d %H:%M") if req.decision_at else "",
            ]
        )

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue(), len(rows)


def build_requests_pdf_bytes(queryset: QuerySet[Request]) -> tuple[bytes, int]:
    rows = list(queryset[:MAX_EXPORT_ROWS])
    table_rows = []
    for req in rows:
        table_rows.append(
            "<tr>"
            f"<td>{escape(req.reference_number)}</td>"
            f"<td>{escape(req.request_type.name)}</td>"
            f"<td>{escape(req.title)}</td>"
            f"<td>{escape(req.requester.full_name)}</td>"
            f"<td>{escape(req.get_priority_display())}</td>"
            f"<td>{escape(req.get_status_display())}</td>"
            "</tr>"
        )

    html_doc = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
  body {{ font-family: sans-serif; font-size: 11px; color: #0f172a; }}
  h1 {{ color: #0f1d36; font-size: 16px; margin-bottom: 12px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 6px; text-align: left; }}
  th {{ background-color: #0f1d36; color: #ffffff; }}
</style>
</head>
<body>
  <h1>NOVATEC FLOW — Rapport des demandes ({len(rows)} lignes)</h1>
  <table>
    <thead>
      <tr>
        <th>Référence</th>
        <th>Type</th>
        <th>Titre</th>
        <th>Demandeur</th>
        <th>Priorité</th>
        <th>Statut</th>
      </tr>
    </thead>
    <tbody>
      {''.join(table_rows)}
    </tbody>
  </table>
</body>
</html>"""
    from weasyprint import HTML

    pdf_bytes = HTML(string=html_doc).write_pdf()
    return pdf_bytes, len(rows)
