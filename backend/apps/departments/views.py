from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.audit.services import record_audit_event
from apps.departments.models import Department
from apps.departments.serializers import DepartmentSerializer
from apps.identity.permissions import IsAdminRole, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip


class ActiveDepartmentListView(generics.ListAPIView):
    """Liste les départements actifs pour les formulaires authentifiés."""

    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.filter(is_active=True)
    pagination_class = None


class AdminDepartmentListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()

    def perform_create(self, serializer) -> None:
        dept = serializer.save()
        record_audit_event(
            action="DEPARTMENT_CREATED",
            entity_type="Department",
            entity_id=dept.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            new_values={"code": dept.code, "name": dept.name},
            ip_address=get_client_ip(self.request),
        )


class AdminDepartmentDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    lookup_field = "id"
    http_method_names = ["get", "patch"]

    def perform_update(self, serializer) -> None:
        instance = self.get_object()
        old_values = {"code": instance.code, "name": instance.name, "is_active": instance.is_active}
        dept = serializer.save()
        record_audit_event(
            action="DEPARTMENT_UPDATED",
            entity_type="Department",
            entity_id=dept.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            old_values=old_values,
            new_values={"code": dept.code, "name": dept.name, "is_active": dept.is_active},
            ip_address=get_client_ip(self.request),
        )
