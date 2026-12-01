from rest_framework import serializers

from apps.configuration.models import Holiday, SystemSetting


class HolidaySerializer(serializers.ModelSerializer):
    class Meta:
        model = Holiday
        fields = ["id", "date", "label", "is_recurring_annual", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_label(self, value: str) -> str:
        return value.strip()


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["key", "value", "description", "updated_at"]
        read_only_fields = ["updated_at"]

    def validate_key(self, value: str) -> str:
        return value.strip().lower()


class SystemSettingUpsertSerializer(serializers.Serializer):
    key = serializers.CharField(max_length=100)
    value = serializers.JSONField()
    description = serializers.CharField(required=False, allow_blank=True, default="")
