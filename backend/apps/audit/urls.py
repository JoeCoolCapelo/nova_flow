from django.urls import path

from apps.audit.views import AuditChainVerifyView, AuditLogListView

urlpatterns = [
    path("", AuditLogListView.as_view(), name="audit-log-list"),
    path("verify-chain/", AuditChainVerifyView.as_view(), name="audit-chain-verify"),
]
