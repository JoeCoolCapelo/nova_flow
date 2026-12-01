from django.urls import path

from apps.configuration.views import (
    AdminHolidayDetailView,
    AdminHolidayListCreateView,
    AdminSettingsView,
)

admin_configuration_urlpatterns = [
    path("holidays/", AdminHolidayListCreateView.as_view(), name="admin-holiday-list"),
    path("holidays/<uuid:id>/", AdminHolidayDetailView.as_view(), name="admin-holiday-detail"),
    path("settings/", AdminSettingsView.as_view(), name="admin-settings"),
]
