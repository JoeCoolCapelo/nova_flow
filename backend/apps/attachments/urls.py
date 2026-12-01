from django.urls import path

from apps.attachments.views import (
    AttachmentDeleteView,
    AttachmentDownloadView,
    RequestAttachmentListCreateView,
)

request_attachment_urlpatterns = [
    path("<uuid:id>/attachments/", RequestAttachmentListCreateView.as_view(), name="request-attachments"),
]

attachment_urlpatterns = [
    path("<uuid:id>/download/", AttachmentDownloadView.as_view(), name="attachment-download"),
    path("<uuid:id>/", AttachmentDeleteView.as_view(), name="attachment-delete"),
]
