from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.identity.models import RoleCode


class IsActiveNonReadOnlyUser(BasePermission):
    """Refuse toute mutation si le compte stagiaire est passé en lecture seule (RG-03)."""

    message = "Votre compte est en lecture seule suite à la fin du stage."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return not getattr(user, "is_read_only", False)


class IsPasswordChangeCompleted(BasePermission):
    """Bloque l'accès aux endpoints métier tant que le mot de passe initial n'a pas été changé."""

    message = "Vous devez modifier votre mot de passe lors de votre première connexion."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and not user.force_password_change)


class IsAdminRole(BasePermission):
    """Accès strictement réservé aux Administrateurs."""

    message = "Action réservée à l'Administrateur."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and hasattr(user, "role")
            and user.role.code == RoleCode.ADMIN
        )


class IsOfficeManagerRole(BasePermission):
    """Accès strictement réservé à l'Office Manager."""

    message = "Action réservée à l'Office Manager."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and hasattr(user, "role")
            and user.role.code == RoleCode.OFFICE_MANAGER
        )


class IsOfficeManagerOrAdmin(BasePermission):
    """Accès réservé à l'Office Manager et à l'Administrateur."""

    message = "Action réservée à l'Office Manager ou à l'Administrateur."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and hasattr(user, "role")
            and user.role.code in {RoleCode.OFFICE_MANAGER, RoleCode.ADMIN}
        )
