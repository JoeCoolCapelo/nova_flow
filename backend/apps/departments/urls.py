from django.urls import path

from apps.departments.views import (
    ActiveDepartmentListView,
    AdminDepartmentDetailView,
    AdminDepartmentListCreateView,
)

urlpatterns = [
    path("", ActiveDepartmentListView.as_view(), name="department-list"),
]

admin_department_urlpatterns = [
    path("departments/", AdminDepartmentListCreateView.as_view(), name="admin-department-list"),
    path("departments/<uuid:id>/", AdminDepartmentDetailView.as_view(), name="admin-department-detail"),
]
