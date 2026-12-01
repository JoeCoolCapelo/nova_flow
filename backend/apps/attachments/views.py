from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attachments.models import Attachment
from apps.attachments.serializers import AttachmentSerializer, AttachmentUploadSerializer
from apps.attachments.services import (
    delete_attachment,
    get_signed_download_url,
    upload_attachment,
)
from apps.identity.permissions import IsActiveNonReadOnlyUser, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip
from apps.requests.views import _get_accessible_request_or_403


class RequestAttachmentListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        attachments = Attachment.objects.filter(request=req).select_related("uploaded_by")
        return Response(AttachmentSerializer(attachments, many=True).data, status=status.HTTP_200_OK)

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = AttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        att = upload_attachment(
            actor=request.user,
            req=req,
            uploaded_file=serializer.validated_data["file"],
            context=serializer.validated_data["context"],
            ip_address=get_client_ip(request),
        )
        return Response(AttachmentSerializer(att).data, status=status.HTTP_201_CREATED)


class AttachmentDownloadView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request, id) -> Response:
        att = generics.get_object_or_404(
            Attachment.objects.select_related("request", "request__requester"),
            id=id,
        )
        _get_accessible_request_or_403(request.user, att.request_id)
        signed_url = get_signed_download_url(
            actor=request.user,
            attachment=att,
            ip_address=get_client_ip(request),
        )
        return Response({"download_url": signed_url, "expires_in_seconds": 300}, status=status.HTTP_200_OK)


class AttachmentDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def delete(self, request: Request, id) -> Response:
        att = generics.get_object_or_404(Attachment.objects.select_related("request"), id=id)
        _get_accessible_request_or_403(request.user, att.request_id)
        delete_attachment(actor=request.user, attachment=att, ip_address=get_client_ip(request))
        return Response(status=status.HTTP_204_NO_CONTENT)
