from rest_framework import serializers

from apps.departments.models import Department
from apps.interns.models import InternProfile


class InternProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    is_active = serializers.BooleanField(source="user.is_active", read_only=True)
    is_read_only = serializers.BooleanField(source="user.is_read_only", read_only=True)
    department_id = serializers.UUIDField(source="department.id", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = InternProfile
        fields = [
            "id",
            "user_id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "is_active",
            "is_read_only",
            "department_id",
            "department_name",
            "school",
            "field_of_study",
            "tutor_name",
            "start_date",
            "planned_end_date",
            "actual_end_date",
            "convention_end_date",
            "status",
            "status_label",
            "status_change_reason",
            "access_read_only_at",
            "deactivated_at",
            "certificate_issued_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class InternProfileCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    department_id = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.filter(is_active=True),
        source="department",
    )
    school = serializers.CharField(max_length=150)
    field_of_study = serializers.CharField(max_length=150)
    tutor_name = serializers.CharField(max_length=150)
    start_date = serializers.DateField()
    planned_end_date = serializers.DateField()
    convention_end_date = serializers.DateField(required=False, allow_null=True)


class InternProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    department_id = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.filter(is_active=True),
        source="department",
        required=False,
    )
    school = serializers.CharField(max_length=150, required=False)
    field_of_study = serializers.CharField(max_length=150, required=False)
    tutor_name = serializers.CharField(max_length=150, required=False)
    convention_end_date = serializers.DateField(required=False, allow_null=True)


class InternDatesUpdateSerializer(serializers.Serializer):
    planned_end_date = serializers.DateField(required=False, allow_null=True)
    actual_end_date = serializers.DateField(required=False, allow_null=True)
    reason = serializers.CharField(min_length=3)

    def validate(self, attrs):
        if attrs.get("planned_end_date") is None and attrs.get("actual_end_date") is None:
            raise serializers.ValidationError(
                "Indiquez au moins une date (fin prévue ou fin effective) à modifier."
            )
        return attrs
