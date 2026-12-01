from django.urls import path

from apps.tasks.views import TaskDetailView, TaskFromChecklistView, TaskListCreateView

urlpatterns = [
    path("", TaskListCreateView.as_view(), name="task-list-create"),
    path("<uuid:id>/", TaskDetailView.as_view(), name="task-detail"),
    path("from-checklist/<uuid:item_id>/", TaskFromChecklistView.as_view(), name="task-from-checklist"),
]
