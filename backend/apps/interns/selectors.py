from datetime import timedelta

from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.interns.models import InternProfile, InternshipStatus


def list_intern_profiles(
    *,
    status: str | None = None,
    department_id: str | None = None,
    school: str | None = None,
    ending_soon: bool = False,
    search: str | None = None,
) -> QuerySet[InternProfile]:
    qs = InternProfile.objects.select_related("user", "department", "created_by").all()

    if status:
        qs = qs.filter(status=status)
    if department_id:
        qs = qs.filter(department_id=department_id)
    if school:
        qs = qs.filter(school__icontains=school.strip())
    if ending_soon:
        today = timezone.localdate()
        limit = today + timedelta(days=30)
        qs = qs.filter(
            status=InternshipStatus.ACTIVE,
            planned_end_date__gte=today,
            planned_end_date__lte=limit,
        )
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(user__first_name__icontains=term)
            | Q(user__last_name__icontains=term)
            | Q(user__email__icontains=term)
            | Q(school__icontains=term)
        )
    return qs
