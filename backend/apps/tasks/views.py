from rest_framework import generics, status
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.checklists.models import ChecklistItem
from apps.identity.models import RoleCode
from apps.identity.permissions import IsPasswordChangeCompleted
from apps.identity.services import get_client_ip
from apps.tasks.models import Task
from apps.tasks.serializers import TaskSerializer
from apps.tasks.services import create_task, create_task_from_checklist_item, soft_delete_task


class TaskPermission(BasePermission):
    """OM : CRUD complet ; Admin : lecture seule ; Stagiaire : refusé (§6 Matrice)."""

    def has_permission(self, request: Request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.role.code == RoleCode.OFFICE_MANAGER:
            return True
        if user.role.code == RoleCode.ADMIN:
            return request.method in SAFE_METHODS
        return False


class TaskListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, TaskPermission]
    serializer_class = TaskSerializer

    def get_queryset(self):
        qs = Task.objects.filter(is_deleted=False).select_related("owner", "related_request", "related_intern")
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        return qs

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = create_task(
            actor=request.user,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, TaskPermission]
    serializer_class = TaskSerializer
    lookup_field = "id"
    http_method_names = ["get", "patch", "delete"]

    def get_queryset(self):
        return Task.objects.filter(is_deleted=False).select_related("owner")

    def perform_update(self, serializer) -> None:
        instance = self.get_object()
        old_status = instance.status
        task = serializer.save()
        if old_status != task.status:
            record_audit_event(
                action="TASK_STATUS_UPDATED",
                entity_type="Task",
                entity_id=task.id,
                actor_id=self.request.user.id,
                actor_role=self.request.user.role.code,
                old_values={"status": old_status},
                new_values={"status": task.status},
                ip_address=get_client_ip(self.request),
            )

    def destroy(self, request: Request, *args, **kwargs) -> Response:
        task = self.get_object()
        soft_delete_task(actor=request.user, task=task, ip_address=get_client_ip(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskFromChecklistView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, TaskPermission]

    def post(self, request: Request, item_id) -> Response:
        item = generics.get_object_or_404(ChecklistItem.objects.select_related("intern_profile__user"), id=item_id)
        task = create_task_from_checklist_item(
            actor=request.user,
            item=item,
            ip_address=get_client_ip(request),
        )
        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)
