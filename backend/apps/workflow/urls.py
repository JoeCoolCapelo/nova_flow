from django.urls import path

from apps.workflow.views import (
    IncidentLowerPriorityView,
    IncidentTransmitView,
    RequestAdminOverrideView,
    RequestAssignmentListView,
    RequestHistoryListView,
    RequestSubmitView,
    RequestTakeChargeView,
    RequestTransitionView,
)

urlpatterns = [
    path("<uuid:id>/submit/", RequestSubmitView.as_view(), name="request-submit"),
    path("<uuid:id>/take-charge/", RequestTakeChargeView.as_view(), name="request-take-charge"),
    path("<uuid:id>/transition/", RequestTransitionView.as_view(), name="request-transition"),
    path("<uuid:id>/override/", RequestAdminOverrideView.as_view(), name="request-override"),
    path("<uuid:id>/transmit/", IncidentTransmitView.as_view(), name="request-transmit"),
    path("<uuid:id>/priority/", IncidentLowerPriorityView.as_view(), name="request-priority"),
    path("<uuid:id>/history/", RequestHistoryListView.as_view(), name="request-history"),
    path("<uuid:id>/assignments/", RequestAssignmentListView.as_view(), name="request-assignments"),
]
