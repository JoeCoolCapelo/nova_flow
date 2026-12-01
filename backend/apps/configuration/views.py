from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.configuration.models import Holiday, SystemSetting
from apps.configuration.serializers import (
    HolidaySerializer,
    SystemSettingSerializer,
    SystemSettingUpsertSerializer,
)
from apps.identity.permissions import IsAdminRole, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip


class AdminHolidayListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = HolidaySerializer
    queryset = Holiday.objects.all()

    def perform_create(self, serializer) -> None:
        holiday = serializer.save()
        record_audit_event(
            action="HOLIDAY_CREATED",
            entity_type="Holiday",
            entity_id=holiday.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            new_values={"date": holiday.date.isoformat(), "label": holiday.label},
            ip_address=get_client_ip(self.request),
        )


class AdminHolidayDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = HolidaySerializer
    queryset = Holiday.objects.all()
    lookup_field = "id"
    http_method_names = ["get", "patch", "delete"]

    def perform_destroy(self, instance: Holiday) -> None:
        h_id = instance.id
        h_date = instance.date.isoformat()
        instance.delete()
        record_audit_event(
            action="HOLIDAY_DELETED",
            entity_type="Holiday",
            entity_id=h_id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            old_values={"date": h_date},
            ip_address=get_client_ip(self.request),
        )


class AdminSettingsView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]

    def get(self, request: Request) -> Response:
        settings_qs = SystemSetting.objects.all()
        return Response(SystemSettingSerializer(settings_qs, many=True).data, status=status.HTTP_200_OK)

    def put(self, request: Request) -> Response:
        serializer = SystemSettingUpsertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        key = serializer.validated_data["key"].strip().lower()
        existing = SystemSetting.objects.filter(key=key).first()
        old_val = existing.value if existing else None

        setting_obj, _ = SystemSetting.objects.update_or_create(
            key=key,
            defaults={
                "value": serializer.validated_data["value"],
                "description": serializer.validated_data.get("description", ""),
                "updated_by": request.user,
            },
        )
        record_audit_event(
            action="SETTING_UPDATED",
            entity_type="SystemSetting",
            actor_id=request.user.id,
            actor_role=request.user.role.code,
            old_values={"key": key, "value": old_val},
            new_values={"key": key, "value": setting_obj.value},
            ip_address=get_client_ip(request),
        )
        return Response(SystemSettingSerializer(setting_obj).data, status=status.HTTP_200_OK)
