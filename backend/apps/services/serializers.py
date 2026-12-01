from rest_framework import serializers

from apps.services.models import ServiceTeam


class ServiceTeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceTeam
        fields = [
            "id",
            "code",
            "name",
            "contact_name",
            "contact_email",
            "contact_phone",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_code(self, value: str) -> str:
        return value.strip().upper()

    def validate_name(self, value: str) -> str:
        return value.strip()
