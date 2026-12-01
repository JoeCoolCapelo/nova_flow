from datetime import timedelta

from django.utils import timezone

from apps.audit.services import record_audit_event
from apps.checklists.models import ChecklistItem
from apps.identity.models import RoleCode, User
from apps.interns.models import InternProfile
from apps.tasks.models import Task, TaskPriority, TaskStatus


def create_task(
    *,
    actor: User,
    title: str,
    description: str = "",
    related_request=None,
    related_intern: InternProfile | None = None,
    checklist_item: ChecklistItem | None = None,
    due_date=None,
    reminder_at=None,
    priority: str = TaskPriority.NORMAL,
    ip_address: str | None = None,
) -> Task:
    task = Task.objects.create(
        title=title.strip(),
        description=description.strip(),
        owner=actor,
        related_request=related_request,
        related_intern=related_intern,
        checklist_item=checklist_item,
        due_date=due_date,
        reminder_at=reminder_at,
        priority=priority,
        status=TaskStatus.TODO,
    )
    record_audit_event(
        action="TASK_CREATED",
        entity_type="Task",
        entity_id=task.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        new_values={"title": task.title, "priority": task.priority},
        ip_address=ip_address,
    )
    return task


def create_task_from_checklist_item(
    *,
    actor: User,
    item: ChecklistItem,
    ip_address: str | None = None,
) -> Task:
    existing = Task.objects.filter(checklist_item=item, is_deleted=False).first()
    if existing is not None:
        return existing
    return create_task(
        actor=actor,
        title=f"{item.label} — {item.intern_profile.user.full_name}",
        description=f"Tâche générée depuis la checklist ({item.get_checklist_type_display()}).",
        related_intern=item.intern_profile,
        checklist_item=item,
        due_date=timezone.localdate() + timedelta(days=2),
        priority=TaskPriority.HIGH,
        ip_address=ip_address,
    )


def ensure_access_revocation_task(intern_profile: InternProfile) -> Task | None:
    """RG-07 : La fin de stage génère automatiquement une tâche de révocation des accès."""
    title_prefix = f"Révoquer les accès — {intern_profile.user.full_name}"
    existing = Task.objects.filter(
        related_intern=intern_profile,
        title=title_prefix,
        is_deleted=False,
    ).first()
    if existing is not None:
        return existing

    owner = (
        User.objects.filter(role__code=RoleCode.OFFICE_MANAGER, is_active=True).first()
        or intern_profile.created_by
    )
    return Task.objects.create(
        title=title_prefix,
        description="Révocation obligatoire des accès outils, VPN et badges suite à la fin du stage (RG-07).",
        owner=owner,
        related_intern=intern_profile,
        due_date=timezone.localdate(),
        priority=TaskPriority.URGENT,
        status=TaskStatus.TODO,
    )


def soft_delete_task(*, actor: User, task: Task, ip_address: str | None = None) -> None:
    task.is_deleted = True
    task.deleted_at = timezone.now()
    task.save(update_fields=["is_deleted", "deleted_at", "updated_at"])
    record_audit_event(
        action="TASK_DELETED",
        entity_type="Task",
        entity_id=task.id,
        actor_id=actor.id,
        actor_role=actor.role.code,
        ip_address=ip_address,
    )
