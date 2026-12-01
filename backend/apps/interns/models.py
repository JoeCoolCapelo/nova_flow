import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.departments.models import Department


class InternshipStatus(models.TextChoices):
    UPCOMING = "UPCOMING", "À venir"
    ACTIVE = "ACTIVE", "En cours"
    COMPLETED = "COMPLETED", "Terminé"


class InternProfile(models.Model):
    """Fiche stagiaire rattachée 1-à-1 à un compte Stagiaire (RG-01)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="intern_profile",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="interns",
    )
    school = models.CharField(max_length=150)
    field_of_study = models.CharField(max_length=150)
    tutor_name = models.CharField(max_length=150)
    tutor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tutored_interns",
    )

    start_date = models.DateField()
    planned_end_date = models.DateField()
    actual_end_date = models.DateField(null=True, blank=True)
    convention_end_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=InternshipStatus.choices,
        default=InternshipStatus.UPCOMING,
        db_index=True,
    )
    status_change_reason = models.TextField(blank=True)

    access_read_only_at = models.DateTimeField(null=True, blank=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)
    certificate_issued_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_intern_profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "intern_profiles"
        ordering = ["-start_date", "user__last_name"]
        indexes = [
            models.Index(fields=["status", "planned_end_date"], name="intern_status_end_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(planned_end_date__gte=F("start_date")),
                name="intern_planned_end_gte_start",
            ),
        ]

    @property
    def effective_end_date(self):
        return self.actual_end_date or self.planned_end_date

    def __str__(self) -> str:
        return f"{self.user.full_name} ({self.get_status_display()})"
