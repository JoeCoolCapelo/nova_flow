from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.interns.models import InternProfile, InternshipStatus
from apps.tasks.services import ensure_access_revocation_task


@receiver(post_save, sender=InternProfile)
def generate_revocation_task_on_completion(sender, instance: InternProfile, created: bool, **kwargs) -> None:
    if not created and instance.status == InternshipStatus.COMPLETED:
        ensure_access_revocation_task(instance)
