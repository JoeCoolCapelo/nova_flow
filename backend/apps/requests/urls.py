from django.urls import path

from apps.requests.views import (
    ActiveRequestTypeListView,
    AdminRequestTypeDetailView,
    AdminRequestTypeListCreateView,
    RequestAssetReturnView,
    RequestCommentListCreateView,
    RequestDetailView,
    RequestDuplicateCheckView,
    RequestListCreateView,
    RequestPaymentUpdateView,
)

urlpatterns = [
    path("", RequestListCreateView.as_view(), name="request-list-create"),
    path("check-duplicates/", RequestDuplicateCheckView.as_view(), name="request-check-duplicates"),
    path("<uuid:id>/", RequestDetailView.as_view(), name="request-detail"),
    path("<uuid:id>/comments/", RequestCommentListCreateView.as_view(), name="request-comments"),
    path("<uuid:id>/payment/", RequestPaymentUpdateView.as_view(), name="request-payment"),
    path("<uuid:id>/asset-return/", RequestAssetReturnView.as_view(), name="request-asset-return"),
]

request_type_urlpatterns = [
    path("", ActiveRequestTypeListView.as_view(), name="request-type-list"),
]

admin_request_type_urlpatterns = [
    path("request-types/", AdminRequestTypeListCreateView.as_view(), name="admin-request-type-list"),
    path(
        "request-types/<uuid:id>/",
        AdminRequestTypeDetailView.as_view(),
        name="admin-request-type-detail",
    ),
]
