from rest_framework import exceptions, generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.identity.models import RoleCode
from apps.identity.permissions import (
    IsActiveNonReadOnlyUser,
    IsAdminRole,
    IsOfficeManagerOrAdmin,
    IsPasswordChangeCompleted,
)
from apps.identity.services import get_client_ip
from apps.requests.models import Request, RequestType
from apps.requests.selectors import get_visible_comments_for_user, get_visible_requests_for_user
from apps.requests.serializers import (
    CommentCreateSerializer,
    CommentSerializer,
    DuplicateCheckSerializer,
    PaymentStatusUpdateSerializer,
    RequestCreateSerializer,
    RequestSerializer,
    RequestTypeSerializer,
    RequestUpdateSerializer,
)
from apps.requests.services import (
    add_comment,
    create_request,
    delete_draft_request,
    find_potential_duplicates,
    mark_asset_returned,
    update_payment_status,
    update_request,
)


def _get_accessible_request_or_403(user, req_id) -> Request:
    req = generics.get_object_or_404(
        Request.objects.select_related(
            "requester",
            "requester__role",
            "intern_profile",
            "department",
            "request_type",
            "assigned_handler",
        ),
        id=req_id,
    )
    if user.role.code == RoleCode.INTERN and req.requester_id != user.id:
        raise exceptions.PermissionDenied("Vous ne pouvez consulter que vos propres demandes (RG-02).")
    if req.status == "DRAFT" and req.requester_id != user.id:
        raise exceptions.PermissionDenied("Un brouillon n'est visible que de son auteur (RG-11).")
    return req


class ActiveRequestTypeListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]
    serializer_class = RequestTypeSerializer
    queryset = RequestType.objects.filter(is_active=True).select_related("default_service")
    pagination_class = None


class AdminRequestTypeListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = RequestTypeSerializer
    queryset = RequestType.objects.select_related("default_service").all()

    def perform_create(self, serializer) -> None:
        rt = serializer.save()
        record_audit_event(
            action="REQUEST_TYPE_CREATED",
            entity_type="RequestType",
            entity_id=rt.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            new_values={"code": rt.code, "name": rt.name},
            ip_address=get_client_ip(self.request),
        )


class AdminRequestTypeDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = RequestTypeSerializer
    queryset = RequestType.objects.select_related("default_service").all()
    lookup_field = "id"
    http_method_names = ["get", "patch"]

    def perform_update(self, serializer) -> None:
        instance = self.get_object()
        schema_changed = "json_schema" in serializer.validated_data and (
            serializer.validated_data["json_schema"] != instance.json_schema
        )
        rt = serializer.save(
            schema_version=instance.schema_version + 1 if schema_changed else instance.schema_version
        )
        record_audit_event(
            action="REQUEST_TYPE_UPDATED",
            entity_type="RequestType",
            entity_id=rt.id,
            actor_id=self.request.user.id,
            actor_role=self.request.user.role.code,
            new_values={"code": rt.code, "schema_version": rt.schema_version, "is_active": rt.is_active},
            ip_address=get_client_ip(self.request),
        )


class RequestListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return RequestCreateSerializer
        return RequestSerializer

    def get_queryset(self):
        p = self.request.query_params
        return get_visible_requests_for_user(
            user=self.request.user,
            scope=p.get("scope"),
            status=p.get("status"),
            request_type_id=p.get("request_type"),
            priority=p.get("priority"),
            department_id=p.get("department"),
            intern_id=p.get("intern"),
            search=p.get("search"),
        )

    def create(self, request: DRFRequest, *args, **kwargs) -> Response:
        serializer = RequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        req = create_request(
            actor=request.user,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(RequestSerializer(req).data, status=status.HTTP_201_CREATED)


class RequestDetailView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def get(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        return Response(RequestSerializer(req).data, status=status.HTTP_200_OK)

    def patch(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = RequestUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated, diff = update_request(
            actor=request.user,
            req=req,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        if diff and updated.status == "INFO_REQUESTED":
            # Enregistre la modification de contenu dans l'historique workflow (RG-12)
            from apps.workflow.models import RequestStatusHistory

            RequestStatusHistory.objects.create(
                request=updated,
                from_status=updated.status,
                to_status=updated.status,
                actor=request.user,
                comment_or_reason="Contenu modifié suite à demande d'information",
                payload_diff=diff,
            )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)

    def delete(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        delete_draft_request(actor=request.user, req=req, ip_address=get_client_ip(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class RequestDuplicateCheckView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def post(self, request: DRFRequest) -> Response:
        serializer = DuplicateCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        duplicates = find_potential_duplicates(
            requester=request.user,
            request_type=serializer.validated_data["request_type"],
            title=serializer.validated_data["title"],
            data=serializer.validated_data.get("data", {}),
        )
        return Response({"duplicates": duplicates}, status=status.HTTP_200_OK)


class RequestCommentListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def get(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        comments = get_visible_comments_for_user(req=req, user=request.user)
        return Response(CommentSerializer(comments, many=True).data, status=status.HTTP_200_OK)

    def post(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = add_comment(
            actor=request.user,
            req=req,
            body=serializer.validated_data["body"],
            is_internal=serializer.validated_data["is_internal"],
            ip_address=get_client_ip(request),
        )
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class RequestPaymentUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def patch(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = PaymentStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_payment_status(
            actor=request.user,
            req=req,
            payment_status=serializer.validated_data["payment_status"],
            paid_at=serializer.validated_data.get("paid_at"),
            ip_address=get_client_ip(request),
        )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class RequestAssetReturnView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def patch(self, request: DRFRequest, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        updated = mark_asset_returned(
            actor=request.user,
            req=req,
            ip_address=get_client_ip(request),
        )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)
