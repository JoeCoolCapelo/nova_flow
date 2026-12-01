from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import (
    IsActiveNonReadOnlyUser,
    IsAdminRole,
    IsOfficeManagerOrAdmin,
    IsPasswordChangeCompleted,
)
from apps.identity.services import get_client_ip
from apps.requests.serializers import RequestSerializer
from apps.requests.views import _get_accessible_request_or_403
from apps.workflow.serializers import (
    AdminOverrideTransitionSerializer,
    IncidentTransmitSerializer,
    LowerPrioritySerializer,
    RequestAssignmentSerializer,
    RequestStatusHistorySerializer,
    TransitionSerializer,
)
from apps.workflow.services import (
    admin_override_transition,
    execute_transition,
    lower_incident_priority,
    submit_request,
    take_charge_request,
    transmit_incident,
)


class RequestSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        updated = submit_request(actor=request.user, req=req, ip_address=get_client_ip(request))
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class RequestTakeChargeView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        updated = take_charge_request(actor=request.user, req=req, ip_address=get_client_ip(request))
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class RequestTransitionView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsActiveNonReadOnlyUser]

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = TransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = execute_transition(
            actor=request.user,
            req=req,
            to_status=serializer.validated_data["to_status"],
            comment=serializer.validated_data.get("comment", ""),
            reason=serializer.validated_data.get("reason", ""),
            ip_address=get_client_ip(request),
        )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class RequestAdminOverrideView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = AdminOverrideTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = admin_override_transition(
            actor=request.user,
            req=req,
            to_status=serializer.validated_data["to_status"],
            reason=serializer.validated_data["reason"],
            comment=serializer.validated_data.get("comment", ""),
            ip_address=get_client_ip(request),
        )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class IncidentTransmitView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = IncidentTransmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated, assignment = transmit_incident(
            actor=request.user,
            req=req,
            service_team=serializer.validated_data["service_team"],
            contact_name=serializer.validated_data["contact_name"],
            contact_email=serializer.validated_data.get("contact_email", ""),
            comment=serializer.validated_data.get("comment", ""),
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "request": RequestSerializer(updated).data,
                "assignment": RequestAssignmentSerializer(assignment).data,
            },
            status=status.HTTP_200_OK,
        )


class IncidentLowerPriorityView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def patch(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        serializer = LowerPrioritySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = lower_incident_priority(
            actor=request.user,
            req=req,
            new_priority=serializer.validated_data["priority"],
            reason=serializer.validated_data["reason"],
            ip_address=get_client_ip(request),
        )
        return Response(RequestSerializer(updated).data, status=status.HTTP_200_OK)


class RequestHistoryListView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        history = req.status_history.select_related("actor", "actor__role").all()
        return Response(RequestStatusHistorySerializer(history, many=True).data, status=status.HTTP_200_OK)


class RequestAssignmentListView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request, id) -> Response:
        req = _get_accessible_request_or_403(request.user, id)
        assignments = req.assignments.select_related("service_team", "transmitted_by").all()
        return Response(RequestAssignmentSerializer(assignments, many=True).data, status=status.HTTP_200_OK)
