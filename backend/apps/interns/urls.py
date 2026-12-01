from django.urls import path

from apps.interns.views import (
    InternDatesUpdateView,
    InternProfileDetailView,
    InternProfileListCreateView,
    MyInternProfileView,
)

urlpatterns = [
    path("me/", MyInternProfileView.as_view(), name="intern-me"),
    path("", InternProfileListCreateView.as_view(), name="intern-list"),
    path("<uuid:id>/", InternProfileDetailView.as_view(), name="intern-detail"),
    path("<uuid:id>/extend-or-terminate/", InternDatesUpdateView.as_view(), name="intern-dates-update"),
]
