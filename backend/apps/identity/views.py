from django.conf import settings
from django.middleware.csrf import get_token
from django_filters import rest_framework as filters
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.audit.services import record_audit_event
from apps.identity.models import Role, TokenPurpose, User
from apps.identity.permissions import IsAdminRole, IsPasswordChangeCompleted
from apps.identity.serializers import (
    AdminUserCreateSerializer,
    AdminUserListSerializer,
    AdminUserUpdateSerializer,
    CurrentUserSerializer,
    InvitationAcceptSerializer,
    LoginSerializer,
    MfaChallengeCodeSerializer,
    MfaSetupInitiateSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RoleSerializer,
)
from apps.identity.services import (
    TokenPair,
    authenticate_credentials,
    change_user_password,
    confirm_mfa_setup_and_login,
    consume_one_time_token,
    create_managed_user,
    create_one_time_token,
    deactivate_managed_user,
    get_client_ip,
    get_user_agent,
    initiate_mfa_setup,
    logout_session,
    rotate_refresh_token,
    update_managed_user,
    verify_mfa_and_login,
)


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


def _set_auth_cookies(response: Response, tokens: TokenPair) -> None:
    access_max_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    refresh_max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())

    response.set_cookie(
        key=settings.AUTH_COOKIE_ACCESS,
        value=tokens.access,
        max_age=access_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/v1/",
    )
    response.set_cookie(
        key=settings.AUTH_COOKIE_REFRESH,
        value=tokens.refresh,
        max_age=refresh_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/v1/auth/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(settings.AUTH_COOKIE_ACCESS, path="/api/v1/")
    response.delete_cookie(settings.AUTH_COOKIE_REFRESH, path="/api/v1/auth/")


class CsrfTokenView(APIView):
    """Émet le cookie csrftoken pour le client React."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request: Request) -> Response:
        token = get_token(request)
        return Response({"csrfToken": token}, status=status.HTTP_200_OK)


class AuthAPIView(APIView):
    """Base pour les endpoints auth retournant 401 sur AuthenticationFailed sans header Bearer."""

    def get_authenticate_header(self, request: Request) -> str:
        return 'Cookie realm="api"'


class LoginView(AuthAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        outcome = authenticate_credentials(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )

        if outcome.status != "authenticated" or outcome.tokens is None:
            return Response(
                {
                    "status": outcome.status,
                    "challenge_token": outcome.challenge_token,
                },
                status=status.HTTP_200_OK,
            )

        response = Response(
            {
                "status": "authenticated",
                "user": CurrentUserSerializer(outcome.user).data,
            },
            status=status.HTTP_200_OK,
        )
        _set_auth_cookies(response, outcome.tokens)
        get_token(request)
        return response


class MfaSetupView(APIView):
    """Étape 1 de l'enrôlement TOTP obligatoire (OM/Admin) : génère la clé et l'URI."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = MfaSetupInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _, secret, provisioning_uri = initiate_mfa_setup(
            challenge_token=serializer.validated_data["challenge_token"],
        )
        return Response(
            {"secret": secret, "provisioning_uri": provisioning_uri},
            status=status.HTTP_200_OK,
        )


class MfaSetupConfirmView(AuthAPIView):
    """Étape 2 de l'enrôlement TOTP : valide le premier code et ouvre la session."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = MfaChallengeCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = confirm_mfa_setup_and_login(
            challenge_token=serializer.validated_data["challenge_token"],
            code=serializer.validated_data["code"],
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
        response = Response({"status": "authenticated"}, status=status.HTTP_200_OK)
        _set_auth_cookies(response, tokens)
        get_token(request)
        return response


class MfaVerifyView(AuthAPIView):
    """Vérification du code TOTP lors des connexions suivantes (OM/Admin)."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = MfaChallengeCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = verify_mfa_and_login(
            challenge_token=serializer.validated_data["challenge_token"],
            code=serializer.validated_data["code"],
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
        response = Response({"status": "authenticated"}, status=status.HTTP_200_OK)
        _set_auth_cookies(response, tokens)
        get_token(request)
        return response


class RefreshTokenView(AuthAPIView):
    """Renouvelle et fait tourner le refresh token stocké en cookie HttpOnly."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        raw_refresh = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)
        if not raw_refresh:
            return Response(
                {"detail": "Refresh token manquant."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = rotate_refresh_token(
            raw_refresh=raw_refresh,
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
        response = Response({"status": "refreshed"}, status=status.HTTP_200_OK)
        _set_auth_cookies(response, tokens)
        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        logout_session(
            user=request.user,
            session=getattr(request, "auth_session", None),
            ip_address=get_client_ip(request),
        )
        response = Response({"status": "logged_out"}, status=status.HTTP_200_OK)
        _clear_auth_cookies(response)
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(CurrentUserSerializer(request.user).data, status=status.HTTP_200_OK)


class InvitationAcceptView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consume_one_time_token(
            raw_token=serializer.validated_data["token"],
            purpose=TokenPurpose.INVITATION,
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        return Response(
            {"detail": "Compte activé avec succès. Vous pouvez maintenant vous connecter."},
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(APIView):
    """Réponse strictement neutre pour empêcher la découverte de comptes (§6.A / §9.2)."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.select_related("role").filter(email=email, is_active=True).first()
        if user is not None:
            create_one_time_token(user=user, purpose=TokenPurpose.PASSWORD_RESET)
            record_audit_event(
                action="AUTH_PASSWORD_RESET_REQUESTED",
                entity_type="User",
                entity_id=user.id,
                actor_id=user.id,
                actor_role=user.role.code,
                ip_address=get_client_ip(request),
                user_agent=get_user_agent(request),
            )
        return Response(
            {
                "detail": "Si cette adresse correspond à un compte actif, un lien de réinitialisation a été envoyé."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consume_one_time_token(
            raw_token=serializer.validated_data["token"],
            purpose=TokenPurpose.PASSWORD_RESET,
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        return Response(
            {"detail": "Mot de passe réinitialisé avec succès."},
            status=status.HTTP_200_OK,
        )


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change_user_password(
            user=request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
            ip_address=get_client_ip(request),
        )
        response = Response(
            {"detail": "Mot de passe modifié. Veuillez vous reconnecter."},
            status=status.HTTP_200_OK,
        )
        _clear_auth_cookies(response)
        return response


class AdminUserFilter(filters.FilterSet):
    role_code = filters.CharFilter(field_name="role__code")

    class Meta:
        model = User
        fields = ["is_active", "mfa_enabled", "role_code"]


class AdminUserListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    filterset_class = AdminUserFilter
    ordering_fields = ["created_at", "last_name", "email"]

    def get_queryset(self):
        return User.objects.select_related("role").all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminUserCreateSerializer
        return AdminUserListSerializer

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, _invitation_token = create_managed_user(
            actor=request.user,
            email=serializer.validated_data["email"],
            first_name=serializer.validated_data["first_name"],
            last_name=serializer.validated_data["last_name"],
            phone=serializer.validated_data.get("phone", ""),
            role_code=serializer.validated_data["role_code"],
            ip_address=get_client_ip(request),
        )
        return Response(AdminUserListSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    lookup_field = "id"
    http_method_names = ["get", "patch"]

    def get_queryset(self):
        return User.objects.select_related("role").all()

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdminUserUpdateSerializer
        return AdminUserListSerializer

    def patch(self, request: Request, *args, **kwargs) -> Response:
        target = self.get_object()
        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_managed_user(
            actor=request.user,
            target=target,
            ip_address=get_client_ip(request),
            **serializer.validated_data,
        )
        return Response(AdminUserListSerializer(updated).data, status=status.HTTP_200_OK)


class AdminUserDeactivateView(APIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]

    def post(self, request: Request, id) -> Response:
        target = generics.get_object_or_404(User.objects.select_related("role"), id=id)
        updated = deactivate_managed_user(
            actor=request.user,
            target=target,
            ip_address=get_client_ip(request),
        )
        return Response(AdminUserListSerializer(updated).data, status=status.HTTP_200_OK)


class AdminRoleListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsPasswordChangeCompleted, IsAdminRole]
    serializer_class = RoleSerializer
    queryset = Role.objects.all()
    pagination_class = None
