import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("interns", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ChecklistTemplate",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "checklist_type",
                    models.CharField(
                        choices=[("ARRIVAL", "Arrivée"), ("EXIT", "Sortie")],
                        db_index=True,
                        max_length=16,
                    ),
                ),
                ("label", models.CharField(max_length=200)),
                ("is_required", models.BooleanField(default=True)),
                ("generates_task", models.BooleanField(default=False)),
                ("sort_order", models.PositiveSmallIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "db_table": "checklist_templates",
                "ordering": ["checklist_type", "sort_order", "label"],
            },
        ),
        migrations.CreateModel(
            name="ChecklistItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "checklist_type",
                    models.CharField(
                        choices=[("ARRIVAL", "Arrivée"), ("EXIT", "Sortie")],
                        db_index=True,
                        max_length=16,
                    ),
                ),
                ("label", models.CharField(max_length=200)),
                ("is_required", models.BooleanField(default=True)),
                ("is_completed", models.BooleanField(default=False)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("generates_task", models.BooleanField(default=False)),
                ("sort_order", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "completed_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="completed_checklist_items",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "intern_profile",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="checklist_items",
                        to="interns.internprofile",
                    ),
                ),
                (
                    "template",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="items",
                        to="checklists.checklisttemplate",
                    ),
                ),
            ],
            options={
                "db_table": "checklist_items",
                "ordering": ["checklist_type", "sort_order", "created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="checklistitem",
            index=models.Index(fields=["intern_profile", "checklist_type"], name="chk_intern_type_idx"),
        ),
    ]
