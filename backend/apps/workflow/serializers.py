from rest_framework import serializers

from apps.requests.models import RequestPriority
from apps.services.models import ServiceTeam
from apps.workflow.models import RequestAssignment, RequestStatusHistory


class RequestStatusHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True)
    actor_role = serializers.CharField(source="actor.role.code", read_only=True)

    class Meta:
        model = RequestStatusHistory
        fields = [
            "id",
            "from_status",
            "to_status",
            "actor_id",
            "actor_name",
            "actor_role",
            "is_admin_override",
            "comment_or_reason",
            "payload_diff",
            "created_at",
        ]
        read_only_fields = fields


class RequestAssignmentSerializer(serializers.ModelSerializer):
    service_team_name = serializers.CharField(source="service_team.name", read_only=True)
    transmitted_by_name = serializers.CharField(source="transmitted_by.full_name", read_only=True)

    class Meta:
        model = RequestAssignment
        fields = [
            "id",
            "service_team_id",
            "service_team_name",
            "contact_name",
            "contact_email",
            "transmitted_by_name",
            "transmitted_at",
            "service_feedback",
            "feedback_received_at",
            "status",
        ]
        read_only_fields = fields


class TransitionSerializer(serializers.Serializer):
    to_status = serializers.CharField(max_length=24)
    comment = serializers.CharField(required=False, allow_blank=True, default="")
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class AdminOverrideTransitionSerializer(serializers.Serializer):
    to_status = serializers.CharField(max_length=24)
    reason = serializers.CharField(min_length=3)
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class IncidentTransmitSerializer(serializers.Serializer):
    service_team_id = serializers.PrimaryKeyRelatedField(
        queryset=ServiceTeam.objects.filter(is_active=True),
        source="service_team",
    )
    contact_name = serializers.CharField(max_length=120)
    contact_email = serializers.EmailField(required=False, allow_blank=True, default="")
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class LowerPrioritySerializer(serializers.Serializer):
    priority = serializers.ChoiceField(choices=RequestPriority.choices)
    reason = serializers.CharField(min_length=3)
