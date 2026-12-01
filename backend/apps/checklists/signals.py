from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.checklists.services import instantiate_default_checklists
from apps.interns.models import InternProfile


@receiver(post_save, sender=InternProfile)
def create_default_checklists_on_intern_creation(sender, instance: InternProfile, created: bool, **kwargs) -> None:
    if created:
        instantiate_default_checklists(instance)
