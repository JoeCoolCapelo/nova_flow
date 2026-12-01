import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ReminderRule",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("event_code", models.CharField(max_length=64, unique=True)),
                ("recipient_role", models.CharField(max_length=32)),
                ("delay_value", models.PositiveSmallIntegerField()),
                (
                    "delay_unit",
                    models.CharField(
                        choices=[
                            ("BUSINESS_HOURS", "Heures ouvrées"),
                            ("BUSINESS_DAYS", "Jours ouvrés"),
                            ("CALENDAR_DAYS", "Jours calendaires"),
                        ],
                        max_length=24,
                    ),
                ),
                ("escalate_after_value", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("escalate_to_role", models.CharField(blank=True, max_length=32)),
                ("max_reminders", models.PositiveSmallIntegerField(default=3)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "db_table": "reminder_rules",
                "ordering": ["event_code"],
            },
        ),
        migrations.CreateModel(
            name="Notification",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("event_type", models.CharField(db_index=True, max_length=64)),
                ("title", models.CharField(max_length=200)),
                ("body", models.TextField()),
                ("related_entity_type", models.CharField(blank=True, max_length=64)),
                ("related_entity_id", models.UUIDField(blank=True, null=True)),
                ("is_read", models.BooleanField(db_index=True, default=False)),
                ("read_at", models.DateTimeField(blank=True, null=True)),
                (
                    "email_status",
                    models.CharField(
                        choices=[
                            ("PENDING", "En attente"),
                            ("SENT", "Envoyé"),
                            ("FAILED", "Échec"),
                            ("SKIPPED", "Ignoré"),
                        ],
                        default="PENDING",
                        max_length=16,
                    ),
                ),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "recipient",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="notifications",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "notifications",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ReminderLog",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("event_code", models.CharField(db_index=True, max_length=64)),
                ("entity_type", models.CharField(max_length=64)),
                ("entity_id", models.UUIDField(db_index=True)),
                ("step_number", models.PositiveSmallIntegerField()),
                ("sent_at", models.DateTimeField(auto_now_add=True)),
                (
                    "recipient",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reminder_logs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "reminder_logs",
                "unique_together": {("event_code", "entity_id", "step_number")},
            },
        ),
        migrations.AddIndex(
            model_name="notification",
            index=models.Index(fields=["recipient", "is_read", "-created_at"], name="notif_recip_read_idx"),
        ),
    ]
