from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Sérialiseur lecture seule du journal d'audit."""

    class Meta:
        model = AuditLog
        fields = [
            "event_uuid",
            "actor_id",
            "actor_role",
            "action",
            "entity_type",
            "entity_id",
            "old_values",
            "new_values",
            "ip_address",
            "user_agent",
            "previous_hash",
            "row_hash",
            "created_at",
        ]
        read_only_fields = fields
