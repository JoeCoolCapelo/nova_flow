import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("departments", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="InternProfile",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("school", models.CharField(max_length=150)),
                ("field_of_study", models.CharField(max_length=150)),
                ("tutor_name", models.CharField(max_length=150)),
                ("start_date", models.DateField()),
                ("planned_end_date", models.DateField()),
                ("actual_end_date", models.DateField(blank=True, null=True)),
                ("convention_end_date", models.DateField(blank=True, null=True)),
                (
                    "status",
                    models.CharField(
                        choices=[("UPCOMING", "À venir"), ("ACTIVE", "En cours"), ("COMPLETED", "Terminé")],
                        db_index=True,
                        default="UPCOMING",
                        max_length=20,
                    ),
                ),
                ("status_change_reason", models.TextField(blank=True)),
                ("access_read_only_at", models.DateTimeField(blank=True, null=True)),
                ("deactivated_at", models.DateTimeField(blank=True, null=True)),
                ("certificate_issued_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="created_intern_profiles",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "department",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="interns",
                        to="departments.department",
                    ),
                ),
                (
                    "tutor_user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="tutored_interns",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="intern_profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "intern_profiles",
                "ordering": ["-start_date", "user__last_name"],
            },
        ),
        migrations.AddIndex(
            model_name="internprofile",
            index=models.Index(fields=["status", "planned_end_date"], name="intern_status_end_idx"),
        ),
        migrations.AddConstraint(
            model_name="internprofile",
            constraint=models.CheckConstraint(
                condition=models.Q(("planned_end_date__gte", models.F("start_date"))),
                name="intern_planned_end_gte_start",
            ),
        ),
    ]
