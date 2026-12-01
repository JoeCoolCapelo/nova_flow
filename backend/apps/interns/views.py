from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.models import RoleCode
from apps.identity.permissions import IsOfficeManagerOrAdmin, IsPasswordChangeCompleted
from apps.identity.services import get_client_ip
from apps.interns.models import InternProfile
from apps.interns.selectors import list_intern_profiles
from apps.interns.serializers import (
    InternDatesUpdateSerializer,
    InternProfileCreateSerializer,
    InternProfileSerializer,
    InternProfileUpdateSerializer,
)
from apps.interns.services import (
    create_intern_profile,
    update_intern_dates,
    update_intern_profile_info,
)


class MyInternProfileView(APIView):
    """Permet au stagiaire de consulter uniquement sa propre fiche (RG-02)."""

    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted]

    def get(self, request: Request) -> Response:
        if request.user.role.code != RoleCode.INTERN:
            return Response(
                {"detail": "Cet endpoint est réservé aux stagiaires."},
                status=status.HTTP_403_FORBIDDEN,
            )
        profile = generics.get_object_or_404(
            InternProfile.objects.select_related("user", "department"),
            user=request.user,
        )
        return Response(InternProfileSerializer(profile).data, status=status.HTTP_200_OK)


class InternProfileListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return InternProfileCreateSerializer
        return InternProfileSerializer

    def get_queryset(self):
        params = self.request.query_params
        return list_intern_profiles(
            status=params.get("status"),
            department_id=params.get("department"),
            school=params.get("school"),
            ending_soon=params.get("ending_soon", "").lower() == "true",
            search=params.get("search"),
        )

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = InternProfileCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile, _invitation_token = create_intern_profile(
            actor=request.user,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(InternProfileSerializer(profile).data, status=status.HTTP_201_CREATED)


class InternProfileDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]
    lookup_field = "id"
    http_method_names = ["get", "patch"]

    def get_queryset(self):
        return InternProfile.objects.select_related("user", "department", "created_by")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return InternProfileUpdateSerializer
        return InternProfileSerializer

    def patch(self, request: Request, *args, **kwargs) -> Response:
        profile = self.get_object()
        serializer = InternProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_intern_profile_info(
            actor=request.user,
            profile=profile,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(InternProfileSerializer(updated).data, status=status.HTTP_200_OK)


class InternDatesUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsOfficeManagerOrAdmin]

    def post(self, request: Request, id) -> Response:
        profile = generics.get_object_or_404(InternProfile.objects.select_related("user"), id=id)
        serializer = InternDatesUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_intern_dates(
            actor=request.user,
            profile=profile,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(InternProfileSerializer(updated).data, status=status.HTTP_200_OK)
