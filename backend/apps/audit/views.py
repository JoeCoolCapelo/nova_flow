from django_filters import rest_framework as filters
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.audit.services import verify_audit_chain
from apps.identity.permissions import IsAdminRole, IsOfficeManagerOrAdmin


class AuditLogFilter(filters.FilterSet):
    date_from = filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = AuditLog
        fields = ["actor_id", "action", "entity_type", "entity_id"]


class AuditLogListView(generics.ListAPIView):
    """Consultation du journal d'audit : complet pour Admin, restreint à ses actions pour OM."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsOfficeManagerOrAdmin]
    filterset_class = AuditLogFilter
    ordering_fields = ["created_at", "id"]

    def get_queryset(self):
        qs = AuditLog.objects.all()
        user = self.request.user
        if user.role.code == "OFFICE_MANAGER":
            return qs.filter(actor_id=user.id)
        return qs


class AuditChainVerifyView(APIView):
    """Vérifie l'intégrité cryptographique de la chaîne SHA-256 (Admin uniquement)."""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request: Request) -> Response:
        is_valid, checked_count, broken_id = verify_audit_chain()
        http_status = status.HTTP_200_OK if is_valid else status.HTTP_409_CONFLICT
        return Response(
            {
                "valid": is_valid,
                "checked_count": checked_count,
                "broken_entry_id": broken_id,
            },
            status=http_status,
        )
