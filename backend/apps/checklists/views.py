from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.checklists.models import ChecklistItem
from apps.checklists.serializers import (
    ChecklistItemSerializer,
    ChecklistItemToggleSerializer,
    CompleteInternshipSerializer,
)
from apps.checklists.services import (
    complete_internship,
    issue_internship_certificate,
    toggle_checklist_item,
)
from apps.identity.models import RoleCode
from apps.identity.permissions import IsOfficeManagerOrAdmin, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip
from apps.interns.models import InternProfile
from apps.interns.serializers import InternProfileSerializer


class InternChecklistListView(APIView):
    """Liste des items arrivée/sortie d'un stagiaire (RG-02 : le stagiaire ne voit que les siens)."""

    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request, intern_id) -> Response:
        profile = generics.get_object_or_404(InternProfile.objects.select_related("user"), id=intern_id)
        if request.user.role.code == RoleCode.INTERN and profile.user_id != request.user.id:
            return Response(
                {"detail": "Accès refusé à la checklist d'un autre stagiaire."},
                status=status.HTTP_403_FORBIDDEN,
            )
        items = ChecklistItem.objects.filter(intern_profile=profile).select_related("completed_by")
        return Response(ChecklistItemSerializer(items, many=True).data, status=status.HTTP_200_OK)


class ChecklistItemToggleView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, intern_id, item_id) -> Response:
        profile = generics.get_object_or_404(InternProfile, id=intern_id)
        item = generics.get_object_or_404(ChecklistItem, id=item_id)
        serializer = ChecklistItemToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = toggle_checklist_item(
            actor=request.user,
            intern_profile=profile,
            item=item,
            is_completed=serializer.validated_data["is_completed"],
            ip_address=get_client_ip(request),
        )
        return Response(ChecklistItemSerializer(updated).data, status=status.HTTP_200_OK)


class CompleteInternshipView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, intern_id) -> Response:
        profile = generics.get_object_or_404(InternProfile.objects.select_related("user"), id=intern_id)
        serializer = CompleteInternshipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = complete_internship(
            actor=request.user,
            intern_profile=profile,
            admin_override_reason=serializer.validated_data.get("admin_override_reason", ""),
            ip_address=get_client_ip(request),
        )
        return Response(InternProfileSerializer(updated).data, status=status.HTTP_200_OK)


class IssueCertificateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, intern_id) -> Response:
        profile = generics.get_object_or_404(InternProfile.objects.select_related("user"), id=intern_id)
        updated = issue_internship_certificate(
            actor=request.user,
            intern_profile=profile,
            ip_address=get_client_ip(request),
        )
        return Response(InternProfileSerializer(updated).data, status=status.HTTP_200_OK)
