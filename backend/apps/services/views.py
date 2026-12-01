from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.audit.services import record_audit_event
from apps.identity.permissions import IsAdminRole, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip
from apps.services.models import ServiceTeam
from apps.services.serializers import ServiceTeamSerializer


class ActiveServiceTeamListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]
    serializer_class = ServiceTeamSerializer
    queryset = ServiceTeam.objects.filter(is_active=True)
    pagination_class = None


class AdminServiceTeamListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = ServiceTeamSerializer
    queryset = ServiceTeam.objects.all()

    def perform_create(self, serializer) -> None:
        service = serializer.save()
        record_audit_event(
            action="SERVICE_TEAM_CREATED",
            entity_type="ServiceTeam",
            entity_id=service.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            new_values={"code": service.code, "name": service.name},
            ip_address=get_client_ip(self.request),
        )


class AdminServiceTeamDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = ServiceTeamSerializer
    queryset = ServiceTeam.objects.all()
    lookup_field = "id"
    http_method_names = ["get", "patch"]

    def perform_update(self, serializer) -> None:
        instance = self.get_object()
        old_values = {
            "name": instance.name,
            "contact_email": instance.contact_email,
            "is_active": instance.is_active,
        }
        service = serializer.save()
        record_audit_event(
            action="SERVICE_TEAM_UPDATED",
            entity_type="ServiceTeam",
            entity_id=service.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            old_values=old_values,
            new_values={
                "name": service.name,
                "contact_email": service.contact_email,
                "is_active": service.is_active,
            },
            ip_address=get_client_ip(self.request),
        )
