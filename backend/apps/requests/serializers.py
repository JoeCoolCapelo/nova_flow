from rest_framework import serializers

from apps.departments.models import Department
from apps.requests.models import Comment, PaymentStatus, Request, RequestPriority, RequestType
from apps.requests.validators import validate_json_schema_definition


class RequestTypeSerializer(serializers.ModelSerializer):
    default_service_name = serializers.CharField(source="default_service.name", read_only=True)

    class Meta:
        model = RequestType
        fields = [
            "id",
            "code",
            "family",
            "name",
            "description",
            "default_service",
            "default_service_name",
            "is_incident",
            "requires_asset_return",
            "tracks_payment",
            "tracks_access_expiration",
            "requires_post_approval_closure",
            "json_schema",
            "schema_version",
            "is_active",
        ]
        read_only_fields = ["id", "schema_version", "default_service_name"]

    def validate_code(self, value: str) -> str:
        return value.strip().upper()

    def validate_json_schema(self, value):
        validate_json_schema_definition(value)
        return value


class CommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)
    author_role = serializers.CharField(source="author.role.code", read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author_id", "author_name", "author_role", "body", "is_internal", "created_at"]
        read_only_fields = fields


class CommentCreateSerializer(serializers.Serializer):
    body = serializers.CharField(min_length=1)
    is_internal = serializers.BooleanField(required=False, default=False)


class RequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source="requester.full_name", read_only=True)
    requester_role = serializers.CharField(source="requester.role.code", read_only=True)
    request_type_code = serializers.CharField(source="request_type.code", read_only=True)
    request_type_name = serializers.CharField(source="request_type.name", read_only=True)
    is_incident = serializers.BooleanField(source="request_type.is_incident", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    assigned_handler_name = serializers.CharField(
        source="assigned_handler.full_name", read_only=True, default=None
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    priority_label = serializers.CharField(source="get_priority_display", read_only=True)

    class Meta:
        model = Request
        fields = [
            "id",
            "reference_number",
            "requester_id",
            "requester_name",
            "requester_role",
            "intern_profile_id",
            "department_id",
            "department_name",
            "request_type_id",
            "request_type_code",
            "request_type_name",
            "is_incident",
            "schema_version",
            "title",
            "description",
            "priority",
            "priority_label",
            "priority_override_reason",
            "status",
            "status_label",
            "assigned_handler_id",
            "assigned_handler_name",
            "data",
            "is_blocking",
            "location",
            "payment_status",
            "paid_at",
            "requires_asset_return",
            "asset_returned_at",
            "access_expires_at",
            "decision_at",
            "closed_at",
            "cancelled_reason",
            "submitted_at",
            "info_requested_at",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class RequestCreateSerializer(serializers.Serializer):
    request_type_id = serializers.PrimaryKeyRelatedField(
        queryset=RequestType.objects.filter(is_active=True).select_related("default_service"),
        source="request_type",
    )
    title = serializers.CharField(max_length=200)
    description = serializers.CharField()
    priority = serializers.ChoiceField(
        choices=RequestPriority.choices,
        required=False,
        default=RequestPriority.NORMAL,
    )
    department_id = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.filter(is_active=True),
        source="department",
        required=False,
        allow_null=True,
    )
    data = serializers.JSONField()


class RequestUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False)
    priority = serializers.ChoiceField(choices=RequestPriority.choices, required=False)
    data = serializers.JSONField(required=False)


class DuplicateCheckSerializer(serializers.Serializer):
    request_type_id = serializers.PrimaryKeyRelatedField(
        queryset=RequestType.objects.filter(is_active=True),
        source="request_type",
    )
    title = serializers.CharField(max_length=200)
    data = serializers.JSONField(required=False, default=dict)


class PaymentStatusUpdateSerializer(serializers.Serializer):
    payment_status = serializers.ChoiceField(choices=[PaymentStatus.TO_PAY, PaymentStatus.PAID])
    paid_at = serializers.DateTimeField(required=False, allow_null=True)
