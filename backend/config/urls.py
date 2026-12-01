from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.attachments.urls import attachment_urlpatterns, request_attachment_urlpatterns
from apps.configuration.urls import admin_configuration_urlpatterns
from apps.departments.urls import admin_department_urlpatterns
from apps.identity.urls import admin_user_urlpatterns, auth_urlpatterns
from apps.requests.urls import admin_request_type_urlpatterns, request_type_urlpatterns
from apps.services.urls import admin_service_urlpatterns
from config.health import HealthCheckView

urlpatterns = [
    path("api/v1/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
    path("api/v1/auth/", include(auth_urlpatterns)),
    path("api/v1/admin/", include(admin_user_urlpatterns)),
    path("api/v1/admin/", include(admin_department_urlpatterns)),
    path("api/v1/admin/", include(admin_service_urlpatterns)),
    path("api/v1/admin/", include(admin_request_type_urlpatterns)),
    path("api/v1/admin/", include(admin_configuration_urlpatterns)),
    path("api/v1/departments/", include("apps.departments.urls")),
    path("api/v1/services/", include("apps.services.urls")),
    path("api/v1/request-types/", include(request_type_urlpatterns)),
    path("api/v1/interns/", include("apps.interns.urls")),
    path("api/v1/interns/", include("apps.checklists.urls")),
    path("api/v1/requests/", include("apps.requests.urls")),
    path("api/v1/requests/", include("apps.workflow.urls")),
    path("api/v1/requests/", include(request_attachment_urlpatterns)),
    path("api/v1/attachments/", include(attachment_urlpatterns)),
    path("api/v1/tasks/", include("apps.tasks.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/reporting/", include("apps.reporting.urls")),
    path("api/v1/audit-logs/", include("apps.audit.urls")),
]
