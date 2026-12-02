from collections import Counter
from datetime import date, timedelta
from typing import Any

from django.db.models import Count, QuerySet
from django.utils import timezone

from apps.identity.models import User
from apps.interns.models import InternProfile, InternshipStatus
from apps.requests.models import PaymentStatus, Request, RequestStatus
from apps.tasks.models import Task, TaskStatus


def get_intern_dashboard_data(user: User) -> dict[str, Any]:
    """Tableau de bord strictement isolé pour le stagiaire connecté (RG-02)."""
    profile = InternProfile.objects.select_related("department").filter(user=user).first()
    my_requests = Request.objects.filter(requester=user).select_related("request_type")

    counts = {
        "drafts": my_requests.filter(status=RequestStatus.DRAFT).count(),
        "in_progress": my_requests.filter(
            status__in=[RequestStatus.SUBMITTED, RequestStatus.IN_PROGRESS, RequestStatus.TRANSMITTED]
        ).count(),
        "info_requested": my_requests.filter(status=RequestStatus.INFO_REQUESTED).count(),
        "incidents_to_confirm": my_requests.filter(
            request_type__is_incident=True,
            status=RequestStatus.RESOLVED,
        ).count(),
    }

    action_required = list(
        my_requests.filter(
            status__in=[RequestStatus.INFO_REQUESTED, RequestStatus.RESOLVED]
        )
        .order_by("-updated_at")[:10]
        .values("id", "reference_number", "title", "status", "request_type__name", "updated_at")
    )
    recent_requests = list(
        my_requests.order_by("-created_at")[:5].values(
            "id", "reference_number", "title", "status", "priority", "request_type__name", "created_at"
        )
    )

    return {
        "profile": {
            "id": str(profile.id),
            "department": profile.department.name,
            "start_date": profile.start_date.isoformat(),
            "planned_end_date": profile.planned_end_date.isoformat(),
            "status": profile.status,
            "is_read_only": user.is_read_only,
        }
        if profile
        else None,
        "counts": counts,
        "action_required": action_required,
        "recent_requests": recent_requests,
    }


def get_management_dashboard_data() -> dict[str, Any]:
    """Tableau de bord Office Manager / Admin (brouillons exclus RG-11)."""
    today = timezone.localdate()
    in_30_days = today + timedelta(days=30)

    non_draft_requests = Request.objects.exclude(status=RequestStatus.DRAFT)

    intern_counts = {
        "upcoming": InternProfile.objects.filter(status=InternshipStatus.UPCOMING).count(),
        "active": InternProfile.objects.filter(status=InternshipStatus.ACTIVE).count(),
        "completed": InternProfile.objects.filter(status=InternshipStatus.COMPLETED).count(),
        "ending_soon": InternProfile.objects.filter(
            status=InternshipStatus.ACTIVE,
            planned_end_date__gte=today,
            planned_end_date__lte=in_30_days,
        ).count(),
    }

    request_counts = {
        "submitted": non_draft_requests.filter(status=RequestStatus.SUBMITTED).count(),
        "in_progress": non_draft_requests.filter(
            status__in=[RequestStatus.IN_PROGRESS, RequestStatus.TRANSMITTED]
        ).count(),
        "blocking_incidents": non_draft_requests.filter(
            is_blocking=True,
            status__in=[RequestStatus.SUBMITTED, RequestStatus.IN_PROGRESS, RequestStatus.TRANSMITTED],
        ).count(),
        "unpaid_approved": non_draft_requests.filter(
            status__in=[RequestStatus.APPROVED, RequestStatus.CLOSED],
            payment_status=PaymentStatus.TO_PAY,
        ).count(),
    }

    urgent_queue = list(
        non_draft_requests.filter(
            status__in=[RequestStatus.SUBMITTED, RequestStatus.IN_PROGRESS, RequestStatus.TRANSMITTED]
        )
        .order_by("-is_blocking", "-priority", "submitted_at")[:10]
        .values(
            "id",
            "reference_number",
            "title",
            "status",
            "priority",
            "is_blocking",
            "submitted_at",
            "requester__first_name",
            "requester__last_name",
            "request_type__name",
        )
    )

    ending_interns = list(
        InternProfile.objects.filter(
            status=InternshipStatus.ACTIVE,
            planned_end_date__gte=today,
            planned_end_date__lte=in_30_days,
        )
        .select_related("user", "department")
        .order_by("planned_end_date")[:10]
        .values(
            "id",
            "user__first_name",
            "user__last_name",
            "department__name",
            "planned_end_date",
        )
    )

    open_tasks_count = Task.objects.filter(
        is_deleted=False,
        status__in=[TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED],
    ).count()

    return {
        "intern_counts": intern_counts,
        "request_counts": request_counts,
        "open_tasks_count": open_tasks_count,
        "urgent_queue": urgent_queue,
        "ending_interns": ending_interns,
    }


def get_filtered_non_draft_requests(
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    department_id: str | None = None,
    status: str | None = None,
) -> QuerySet[Request]:
    qs = Request.objects.exclude(status=RequestStatus.DRAFT).select_related(
        "requester",
        "department",
        "request_type",
        "assigned_handler",
    )
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)
    if department_id:
        qs = qs.filter(department_id=department_id)
    if status and status != RequestStatus.DRAFT:
        qs = qs.filter(status=status)
    return qs


def get_kpi_report_data(
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    department_id: str | None = None,
) -> dict[str, Any]:
    qs = get_filtered_non_draft_requests(
        date_from=date_from,
        date_to=date_to,
        department_id=department_id,
    )

    by_status = list(qs.values("status").annotate(total=Count("id")).order_by("-total"))
    by_type = list(
        qs.values("request_type__code", "request_type__name")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    by_department = list(
        qs.values("department__name").annotate(total=Count("id")).order_by("-total")
    )

    # Délai moyen de décision (en heures)
    decided = qs.filter(submitted_at__isnull=False, decision_at__isnull=False).values_list(
        "submitted_at", "decision_at"
    )
    decision_hours = [
        max(0.0, (dec_at - sub_at).total_seconds() / 3600.0)
        for sub_at, dec_at in decided
    ]
    avg_decision_hours = round(sum(decision_hours) / len(decision_hours), 2) if decision_hours else 0.0

    # Incidents : par catégorie, délai de résolution et récurrences par lieu
    incidents_qs = qs.filter(request_type__is_incident=True).exclude(status=RequestStatus.CANCELLED)
    category_counts: Counter[str] = Counter()
    location_category_counts: Counter[tuple[str, str]] = Counter()
    resolution_hours: list[float] = []

    for inc in incidents_qs.values("data", "location", "submitted_at", "resolved_at"):
        cat = str(inc["data"].get("category", "autre"))
        loc = inc["location"].strip() or str(inc["data"].get("location", "")).strip()
        category_counts[cat] += 1
        if loc:
            location_category_counts[(loc, cat)] += 1
        if inc["submitted_at"] and inc["resolved_at"]:
            resolution_hours.append(
                max(0.0, (inc["resolved_at"] - inc["submitted_at"]).total_seconds() / 3600.0)
            )

    recurring_incidents = [
        {"location": loc, "category": cat, "count": count}
        for (loc, cat), count in location_category_counts.most_common()
        if count >= 2
    ]

    # Remboursements & achats approuvés mais non payés (RG-32)
    unpaid_requests = list(
        qs.filter(
            status__in=[RequestStatus.APPROVED, RequestStatus.CLOSED],
            payment_status=PaymentStatus.TO_PAY,
        ).values(
            "id",
            "reference_number",
            "title",
            "requester__first_name",
            "requester__last_name",
            "data",
            "decision_at",
        )
    )

    return {
        "total_requests": qs.count(),
        "by_status": by_status,
        "by_type": by_type,
        "by_department": by_department,
        "avg_decision_hours": avg_decision_hours,
        "incidents_by_category": [
            {"category": k, "count": v} for k, v in category_counts.most_common()
        ],
        "avg_incident_resolution_hours": (
            round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else 0.0
        ),
        "recurring_incidents": recurring_incidents,
        "unpaid_approved_requests": unpaid_requests,
    }
