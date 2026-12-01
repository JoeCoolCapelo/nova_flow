import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def create_postgres_gin_index(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(
        "CREATE INDEX IF NOT EXISTS req_data_gin_idx ON requests USING GIN (data jsonb_path_ops);"
    )


def drop_postgres_gin_index(apps, schema_editor) -> None:
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute("DROP INDEX IF EXISTS req_data_gin_idx;")


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("departments", "0001_initial"),
        ("interns", "0001_initial"),
        ("services", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RequestSequence",
            fields=[
                ("year", models.PositiveSmallIntegerField(primary_key=True, serialize=False)),
                ("last_number", models.PositiveIntegerField(default=0)),
            ],
            options={
                "db_table": "request_sequences",
            },
        ),
        migrations.CreateModel(
            name="RequestType",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("code", models.CharField(max_length=48, unique=True)),
                (
                    "family",
                    models.CharField(
                        choices=[
                            ("CURSUS", "Cursus et encadrement"),
                            ("MATERIAL_ENV", "Matériel et environnement"),
                            ("INCIDENT", "Incidents"),
                            ("INTERNSHIP_LIFE", "Vie du stage"),
                        ],
                        db_index=True,
                        max_length=24,
                    ),
                ),
                ("name", models.CharField(max_length=120)),
                ("description", models.TextField(blank=True)),
                ("is_incident", models.BooleanField(default=False)),
                ("requires_asset_return", models.BooleanField(default=False)),
                ("tracks_payment", models.BooleanField(default=False)),
                ("tracks_access_expiration", models.BooleanField(default=False)),
                ("requires_post_approval_closure", models.BooleanField(default=False)),
                ("json_schema", models.JSONField()),
                ("schema_version", models.PositiveIntegerField(default=1)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "default_service",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="default_request_types",
                        to="services.serviceteam",
                    ),
                ),
            ],
            options={
                "db_table": "request_types",
                "ordering": ["family", "name"],
            },
        ),
        migrations.CreateModel(
            name="Request",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("reference_number", models.CharField(db_index=True, max_length=24, unique=True)),
                ("schema_version", models.PositiveIntegerField(default=1)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField()),
                (
                    "priority",
                    models.CharField(
                        choices=[("NORMAL", "Normale"), ("HIGH", "Haute"), ("URGENT", "Urgente")],
                        db_index=True,
                        default="NORMAL",
                        max_length=16,
                    ),
                ),
                ("priority_override_reason", models.TextField(blank=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("DRAFT", "Brouillon"),
                            ("SUBMITTED", "Soumise"),
                            ("IN_PROGRESS", "En cours de traitement"),
                            ("INFO_REQUESTED", "Information demandée"),
                            ("TRANSMITTED", "Transmise"),
                            ("RESOLVED", "Résolue"),
                            ("APPROVED", "Approuvée"),
                            ("REJECTED", "Rejetée"),
                            ("CANCELLED", "Annulée"),
                            ("CLOSED", "Clôturée"),
                        ],
                        db_index=True,
                        default="DRAFT",
                        max_length=24,
                    ),
                ),
                ("data", models.JSONField(default=dict)),
                ("is_blocking", models.BooleanField(default=False)),
                ("location", models.CharField(blank=True, max_length=200)),
                (
                    "payment_status",
                    models.CharField(
                        choices=[
                            ("NOT_APPLICABLE", "Non applicable"),
                            ("TO_PAY", "À payer"),
                            ("PAID", "Payé"),
                        ],
                        default="NOT_APPLICABLE",
                        max_length=16,
                    ),
                ),
                ("paid_at", models.DateTimeField(blank=True, null=True)),
                ("requires_asset_return", models.BooleanField(default=False)),
                ("asset_returned_at", models.DateTimeField(blank=True, null=True)),
                ("access_expires_at", models.DateField(blank=True, null=True)),
                ("decision_at", models.DateTimeField(blank=True, null=True)),
                ("closed_at", models.DateTimeField(blank=True, null=True)),
                ("cancelled_reason", models.TextField(blank=True)),
                ("submitted_at", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("info_requested_at", models.DateTimeField(blank=True, null=True)),
                ("resolved_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "assigned_handler",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="handled_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "decision_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="decided_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "department",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="requests",
                        to="departments.department",
                    ),
                ),
                (
                    "intern_profile",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="requests",
                        to="interns.internprofile",
                    ),
                ),
                (
                    "request_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="requests",
                        to="requests.requesttype",
                    ),
                ),
                (
                    "requester",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="submitted_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "requests",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Comment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("body", models.TextField()),
                ("is_internal", models.BooleanField(db_index=True, default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "author",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="request_comments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "request",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="comments",
                        to="requests.request",
                    ),
                ),
            ],
            options={
                "db_table": "comments",
                "ordering": ["created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="request",
            index=models.Index(fields=["status", "priority", "-created_at"], name="req_queue_idx"),
        ),
        migrations.AddIndex(
            model_name="request",
            index=models.Index(fields=["requester", "status"], name="req_requester_status_idx"),
        ),
        migrations.AddIndex(
            model_name="request",
            index=models.Index(fields=["request_type", "location", "status"], name="req_incident_cluster_idx"),
        ),
        migrations.RunPython(create_postgres_gin_index, reverse_code=drop_postgres_gin_index),
    ]
