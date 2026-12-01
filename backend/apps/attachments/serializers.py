from rest_framework import serializers

from apps.attachments.models import Attachment, AttachmentContext


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)

    class Meta:
        model = Attachment
        fields = [
            "id",
            "request_id",
            "uploaded_by_name",
            "original_filename",
            "mime_type",
            "size_bytes",
            "scan_status",
            "exif_stripped",
            "context",
            "created_at",
        ]
        read_only_fields = fields


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    context = serializers.ChoiceField(
        choices=AttachmentContext.choices,
        required=False,
        default=AttachmentContext.REQUEST_DOC,
    )
