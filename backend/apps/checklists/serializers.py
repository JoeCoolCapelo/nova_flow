from rest_framework import serializers

from apps.checklists.models import ChecklistItem


class ChecklistItemSerializer(serializers.ModelSerializer):
    completed_by_name = serializers.CharField(source="completed_by.full_name", read_only=True, default=None)

    class Meta:
        model = ChecklistItem
        fields = [
            "id",
            "checklist_type",
            "label",
            "is_required",
            "is_completed",
            "completed_at",
            "completed_by_name",
            "generates_task",
            "sort_order",
        ]
        read_only_fields = fields


class ChecklistItemToggleSerializer(serializers.Serializer):
    is_completed = serializers.BooleanField()


class CompleteInternshipSerializer(serializers.Serializer):
    admin_override_reason = serializers.CharField(required=False, allow_blank=True, default="")
