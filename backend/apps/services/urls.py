from django.urls import path

from apps.services.views import (
    ActiveServiceTeamListView,
    AdminServiceTeamDetailView,
    AdminServiceTeamListCreateView,
)

urlpatterns = [
    path("", ActiveServiceTeamListView.as_view(), name="service-list"),
]

admin_service_urlpatterns = [
    path("services/", AdminServiceTeamListCreateView.as_view(), name="admin-service-list"),
    path("services/<uuid:id>/", AdminServiceTeamDetailView.as_view(), name="admin-service-detail"),
]
