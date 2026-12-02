from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, CSRFCheck
from rest_framework.request import Request
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

from apps.identity.models import User, UserSession


def _enforce_csrf(request: Request) -> None:
    """Applique le contrôle CSRF Django sur les requêtes mutantes utilisant des cookies."""
    check = CSRFCheck(lambda _req: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise exceptions.PermissionDenied(f"Échec CSRF : {reason}")


class CookieJWTAuthentication(BaseAuthentication):
    """Authentifie l'utilisateur via le cookie HttpOnly novatec_access + session active."""

    def authenticate_header(self, request: Request) -> str:
        return 'Cookie realm="api"'

    def authenticate(self, request: Request) -> tuple[User, AccessToken] | None:
        raw_token = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS)
        if not raw_token:
            return None

        try:
            token = AccessToken(raw_token)
        except TokenError as exc:
            raise exceptions.AuthenticationFailed("Jeton d'accès invalide ou expiré.") from exc

        user_id = token.get("user_id")
        session_id = token.get("session_id")
        token_version = token.get("token_version")
        if not user_id or not session_id or token_version is None:
            raise exceptions.AuthenticationFailed("Jeton d'accès incomplet.")

        user = (
            User.objects.select_related("role")
            .filter(id=user_id, is_active=True)
            .first()
        )
        if user is None or user.token_version != token_version:
            raise exceptions.AuthenticationFailed("Session invalide ou compte désactivé.")

        session = UserSession.objects.filter(
            id=session_id,
            user_id=user.id,
            revoked_at__isnull=True,
        ).first()
        if session is None:
            raise exceptions.AuthenticationFailed("Session révoquée.")

        now = timezone.now()
        if session.expires_at <= now:
            session.revoked_at = now
            session.save(update_fields=["revoked_at"])
            raise exceptions.AuthenticationFailed("Session expirée.")

        inactivity_limit = timedelta(minutes=settings.AUTH_INACTIVITY_TIMEOUT_MINUTES)
        if now - session.last_activity_at > inactivity_limit:
            session.revoked_at = now
            session.save(update_fields=["revoked_at"])
            raise exceptions.AuthenticationFailed("Déconnexion automatique après 30 minutes d'inactivité.")

        if request.method not in ("GET", "HEAD", "OPTIONS", "TRACE"):
            _enforce_csrf(request)

        # Amortit les écritures DB sur l'activité (mise à jour au plus une fois par minute)
        if (now - session.last_activity_at) >= timedelta(seconds=60):
            UserSession.objects.filter(id=session.id).update(last_activity_at=now)
            User.objects.filter(id=user.id).update(last_activity_at=now)

        request.auth_session = session  # type: ignore[attr-defined]
        return user, token
