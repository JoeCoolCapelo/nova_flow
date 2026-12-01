import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("requests", "0001_initial"),
        ("services", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="WorkflowTransition",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "scope",
                    models.CharField(
                        choices=[("STANDARD", "Demande standard"), ("INCIDENT", "Incident")],
                        db_index=True,
                        max_length=16,
                    ),
                ),
                ("from_status", models.CharField(db_index=True, max_length=24)),
                ("to_status", models.CharField(db_index=True, max_length=24)),
                ("allowed_role_code", models.CharField(max_length=32)),
                ("requires_comment", models.BooleanField(default=False)),
                ("requires_reason", models.BooleanField(default=False)),
                ("condition_key", models.CharField(blank=True, max_length=64)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "db_table": "workflow_transitions",
                "ordering": ["scope", "from_status", "to_status"],
                "unique_together": {("scope", "from_status", "to_status", "allowed_role_code")},
            },
        ),
        migrations.CreateModel(
            name="RequestStatusHistory",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("from_status", models.CharField(max_length=24)),
                ("to_status", models.CharField(max_length=24)),
                ("is_admin_override", models.BooleanField(default=False)),
                ("comment_or_reason", models.TextField(blank=True)),
                ("payload_diff", models.JSONField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "actor",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="workflow_actions",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "request",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="status_history",
                        to="requests.request",
                    ),
                ),
            ],
            options={
                "db_table": "request_status_history",
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="RequestAssignment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("contact_name", models.CharField(max_length=120)),
                ("contact_email", models.EmailField(blank=True, max_length=254)),
                ("transmitted_at", models.DateTimeField(auto_now_add=True)),
                ("service_feedback", models.TextField(blank=True)),
                ("feedback_received_at", models.DateTimeField(blank=True, null=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PENDING", "En attente de retour"),
                            ("RESPONDED", "Retour reçu"),
                            ("CLOSED", "Clôturée"),
                        ],
                        default="PENDING",
                        max_length=16,
                    ),
                ),
                (
                    "request",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="assignments",
                        to="requests.request",
                    ),
                ),
                (
                    "service_team",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="assignments",
                        to="services.serviceteam",
                    ),
                ),
                (
                    "transmitted_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="transmitted_assignments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "request_assignments",
                "ordering": ["-transmitted_at"],
            },
        ),
    ]
