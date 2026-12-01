from django.db import migrations


def seed_initial_roles(apps, schema_editor) -> None:
    Role = apps.get_model("identity", "Role")
    defaults = [
        ("INTERN", "Stagiaire", "Crée et suit ses demandes et incidents"),
        ("OFFICE_MANAGER", "Office Manager", "Gère les stagiaires, checklists, tâches et traite les demandes"),
        ("ADMIN", "Administrateur", "Administre comptes, référentiels, paramètres et audit"),
    ]
    for code, name, description in defaults:
        Role.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": description},
        )


def reverse_seed_roles(apps, schema_editor) -> None:
    Role = apps.get_model("identity", "Role")
    Role.objects.filter(code__in=["INTERN", "OFFICE_MANAGER", "ADMIN"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("identity", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_initial_roles, reverse_code=reverse_seed_roles),
    ]
