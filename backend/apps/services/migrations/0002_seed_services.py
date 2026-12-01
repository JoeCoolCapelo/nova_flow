from django.db import migrations


def seed_default_services(apps, schema_editor) -> None:
    ServiceTeam = apps.get_model("services", "ServiceTeam")
    defaults = [
        ("OFFICE_MANAGER", "Office Manager"),
        ("IT", "Informatique"),
        ("MAINTENANCE", "Maintenance"),
        ("PURCHASING", "Achats"),
    ]
    for code, name in defaults:
        ServiceTeam.objects.get_or_create(
            code=code,
            defaults={"name": name, "is_active": True},
        )


def reverse_seed_services(apps, schema_editor) -> None:
    ServiceTeam = apps.get_model("services", "ServiceTeam")
    ServiceTeam.objects.filter(code__in=["OFFICE_MANAGER", "IT", "MAINTENANCE", "PURCHASING"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_default_services, reverse_code=reverse_seed_services),
    ]
