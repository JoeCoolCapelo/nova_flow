from django.urls import path

from apps.identity.views import (
    AdminRoleListView,
    AdminUserDeactivateView,
    AdminUserDetailView,
    AdminUserListCreateView,
    CsrfTokenView,
    InvitationAcceptView,
    LoginView,
    LogoutView,
    MeView,
    MfaSetupConfirmView,
    MfaSetupView,
    MfaVerifyView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RefreshTokenView,
)

auth_urlpatterns = [
    path("csrf/", CsrfTokenView.as_view(), name="auth-csrf"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("mfa/setup/", MfaSetupView.as_view(), name="auth-mfa-setup"),
    path("mfa/setup/confirm/", MfaSetupConfirmView.as_view(), name="auth-mfa-setup-confirm"),
    path("mfa/verify/", MfaVerifyView.as_view(), name="auth-mfa-verify"),
    path("refresh/", RefreshTokenView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("invitations/accept/", InvitationAcceptView.as_view(), name="auth-invitation-accept"),
    path("password/reset-request/", PasswordResetRequestView.as_view(), name="auth-password-reset-request"),
    path("password/reset-confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("password/change/", PasswordChangeView.as_view(), name="auth-password-change"),
]

admin_user_urlpatterns = [
    path("users/", AdminUserListCreateView.as_view(), name="admin-user-list"),
    path("users/<uuid:id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("users/<uuid:id>/deactivate/", AdminUserDeactivateView.as_view(), name="admin-user-deactivate"),
    path("roles/", AdminRoleListView.as_view(), name="admin-role-list"),
]
