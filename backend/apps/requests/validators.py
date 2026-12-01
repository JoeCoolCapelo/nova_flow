from datetime import date, timedelta
from typing import Any

import jsonschema
from django.utils import timezone
from jsonschema import Draft202012Validator, FormatChecker

from apps.configuration.business_days import count_business_days
from apps.configuration.services import get_holiday_dates
from apps.identity.models import User
from apps.identity.services import BusinessRuleError
from apps.interns.models import InternProfile
from apps.requests.models import Request, RequestStatus, RequestType

ALLOWED_CURRENCY = "XOF"


def validate_json_schema_definition(schema: dict[str, Any]) -> None:
    """Valide qu'un schéma configuré par l'Admin est conforme à JSON Schema Draft 2020-12."""
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise BusinessRuleError({"json_schema": "Le schéma racine doit être un objet JSON Schema valide."})
    try:
        Draft202012Validator.check_schema(schema)
    except jsonschema.SchemaError as exc:
        raise BusinessRuleError({"json_schema": f"Schéma JSON invalide : {exc.message}"}) from exc


def validate_and_enrich_request_data(
    *,
    request_type: RequestType,
    raw_data: dict[str, Any],
    requester: User,
    intern_profile: InternProfile | None,
    exclude_request_id=None,
    is_submitting: bool = False,
    has_attachment: bool = False,
) -> tuple[dict[str, Any], date | None]:
    """Valide strictement le JSONB contre le schéma et applique les règles RG-30 à RG-35."""
    if not isinstance(raw_data, dict):
        raise BusinessRuleError({"data": "Le champ data doit être un objet JSON."})

    data = dict(raw_data)
    validator = Draft202012Validator(request_type.json_schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        formatted = [f"{'.'.join(str(p) for p in err.path) or 'data'}: {err.message}" for err in errors]
        raise BusinessRuleError({"data": formatted})

    access_expires_at: date | None = None

    # RG-30 : Absences
    if request_type.code == "ABSENCE":
        start_d = date.fromisoformat(data["start_date"])
        end_d = date.fromisoformat(data["end_date"])
        if end_d < start_d:
            raise BusinessRuleError(
                {"data": "La date de fin d'absence doit être supérieure ou égale à la date de début (RG-30)."}
            )

        if intern_profile is not None:
            if start_d < intern_profile.start_date or end_d > intern_profile.effective_end_date:
                raise BusinessRuleError(
                    {"data": "Les dates d'absence doivent être comprises dans la période de stage (RG-30)."}
                )

        today = timezone.localdate()
        if start_d < today:
            if (today - start_d) > timedelta(days=3):
                raise BusinessRuleError(
                    {"data": "Une absence rétroactive est limitée à 3 jours maximum (RG-30)."}
                )
            if is_submitting and not has_attachment:
                raise BusinessRuleError(
                    {"attachments": "Un justificatif est obligatoire pour une absence rétroactive (RG-30)."}
                )

        holidays = get_holiday_dates(start_d.year) | get_holiday_dates(end_d.year)
        data["duration_business_days"] = count_business_days(start_d, end_d, holidays)

        # Chevauchement avec une absence déjà approuvée/clôturée du même demandeur
        approved_absences = Request.objects.filter(
            requester=requester,
            request_type__code="ABSENCE",
            status__in=[RequestStatus.APPROVED, RequestStatus.CLOSED],
        )
        if exclude_request_id is not None:
            approved_absences = approved_absences.exclude(id=exclude_request_id)
        for existing in approved_absences.only("id", "data"):
            ex_start = date.fromisoformat(existing.data["start_date"])
            ex_end = date.fromisoformat(existing.data["end_date"])
            if start_d <= ex_end and end_d >= ex_start:
                raise BusinessRuleError(
                    {"data": "Cette période chevauche déjà une absence approuvée (RG-30)."}
                )

    # RG-31 : Remboursement et achat (montant > 0, devise unique, justificatif obligatoire si remboursement)
    if request_type.code in {"EXPENSE_REIMBURSEMENT", "SUPPLIES_PURCHASE"}:
        amount_key = "amount" if request_type.code == "EXPENSE_REIMBURSEMENT" else "estimated_amount"
        if float(data[amount_key]) <= 0:
            raise BusinessRuleError({"data": "Le montant doit être strictement positif (RG-31)."})
        if data.get("currency") != ALLOWED_CURRENCY:
            raise BusinessRuleError({"data": f"Seule la devise {ALLOWED_CURRENCY} est acceptée (RG-31)."})

    if request_type.code == "EXPENSE_REIMBURSEMENT" and is_submitting and not has_attachment:
        raise BusinessRuleError(
            {"attachments": "Un justificatif est obligatoire pour soumettre un remboursement (RG-31)."}
        )

    # RG-34 : Expiration des accès <= fin du stage
    if request_type.tracks_access_expiration and data.get("access_expires_at"):
        access_expires_at = date.fromisoformat(data["access_expires_at"])
        if intern_profile is not None and access_expires_at > intern_profile.effective_end_date:
            raise BusinessRuleError(
                {"data": "La date d'expiration d'accès ne peut pas dépasser la fin du stage (RG-34)."}
            )

    return data, access_expires_at
