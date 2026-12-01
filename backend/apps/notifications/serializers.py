from rest_framework import serializers

from apps.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "event_type",
            "title",
            "body",
            "related_entity_type",
            "related_entity_id",
            "is_read",
            "read_at",
            "email_status",
            "created_at",
        ]
        read_only_fields = fields
