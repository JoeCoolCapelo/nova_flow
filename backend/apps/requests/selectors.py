from django.db.models import Q, QuerySet

from apps.identity.models import RoleCode, User
from apps.requests.models import Comment, Request, RequestStatus


def get_visible_requests_for_user(
    *,
    user: User,
    scope: str | None = None,
    status: str | None = None,
    request_type_id: str | None = None,
    priority: str | None = None,
    department_id: str | None = None,
    intern_id: str | None = None,
    search: str | None = None,
) -> QuerySet[Request]:
    qs = Request.objects.select_related(
        "requester",
        "requester__role",
        "intern_profile",
        "department",
        "request_type",
        "assigned_handler",
        "decision_by",
    )

    if user.role.code == RoleCode.INTERN or scope == "mine":
        qs = qs.filter(requester=user)
    else:
        # RG-11 : Un brouillon n'est visible que de son auteur
        qs = qs.filter(Q(requester=user) | ~Q(status=RequestStatus.DRAFT))

    if scope == "queue":
        if user.role.code == RoleCode.OFFICE_MANAGER:
            qs = qs.exclude(requester=user).filter(
                status__in=[
                    RequestStatus.SUBMITTED,
                    RequestStatus.IN_PROGRESS,
                    RequestStatus.INFO_REQUESTED,
                    RequestStatus.TRANSMITTED,
                    RequestStatus.RESOLVED,
                ]
            )
        elif user.role.code == RoleCode.ADMIN:
            qs = qs.exclude(requester=user).filter(
                requester__role__code__in=[RoleCode.OFFICE_MANAGER, RoleCode.ADMIN],
                status__in=[
                    RequestStatus.SUBMITTED,
                    RequestStatus.IN_PROGRESS,
                    RequestStatus.INFO_REQUESTED,
                    RequestStatus.TRANSMITTED,
                    RequestStatus.RESOLVED,
                ],
            )

    if status:
        qs = qs.filter(status=status)
    if request_type_id:
        qs = qs.filter(request_type_id=request_type_id)
    if priority:
        qs = qs.filter(priority=priority)
    if department_id:
        qs = qs.filter(department_id=department_id)
    if intern_id:
        qs = qs.filter(intern_profile_id=intern_id)
    if search:
        term = search.strip()
        qs = qs.filter(
            Q(reference_number__icontains=term)
            | Q(title__icontains=term)
            | Q(description__icontains=term)
            | Q(location__icontains=term)
        )
    return qs


def get_visible_comments_for_user(*, req: Request, user: User) -> QuerySet[Comment]:
    qs = req.comments.select_related("author", "author__role")
    if user.role.code == RoleCode.INTERN or req.requester_id == user.id:
        return qs.filter(is_internal=False)
    return qs
