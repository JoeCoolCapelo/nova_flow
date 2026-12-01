from django.urls import path

from apps.checklists.views import (
    ChecklistItemToggleView,
    CompleteInternshipView,
    InternChecklistListView,
    IssueCertificateView,
)

urlpatterns = [
    path("<uuid:intern_id>/checklist/", InternChecklistListView.as_view(), name="intern-checklist"),
    path(
        "<uuid:intern_id>/checklist/<uuid:item_id>/toggle/",
        ChecklistItemToggleView.as_view(),
        name="intern-checklist-toggle",
    ),
    path("<uuid:intern_id>/complete/", CompleteInternshipView.as_view(), name="intern-complete"),
    path(
        "<uuid:intern_id>/issue-certificate/",
        IssueCertificateView.as_view(),
        name="intern-issue-certificate",
    ),
]
