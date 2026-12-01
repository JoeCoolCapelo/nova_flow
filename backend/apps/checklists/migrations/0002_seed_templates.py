from django.db import migrations


def seed_default_checklist_templates(apps, schema_editor) -> None:
    ChecklistTemplate = apps.get_model("checklists", "ChecklistTemplate")
    defaults = [
        # Arrivée (§7.2)
        ("ARRIVAL", "Convention de stage reçue et signée", True, True, 1),
        ("ARRIVAL", "Accès informatiques et badges créés", True, True, 2),
        ("ARRIVAL", "Matériel de travail remis", True, False, 3),
        ("ARRIVAL", "Règlement intérieur signé", True, False, 4),
        # Sortie (§7.2)
        ("EXIT", "Matériel restitué", True, True, 1),
        ("EXIT", "Accès révoqués et désactivés", True, True, 2),
        ("EXIT", "Attestation de stage émise", True, False, 3),
        ("EXIT", "Dossier stagiaire clôturé", True, False, 4),
    ]
    for checklist_type, label, is_required, generates_task, sort_order in defaults:
        ChecklistTemplate.objects.get_or_create(
            checklist_type=checklist_type,
            label=label,
            defaults={
                "is_required": is_required,
                "generates_task": generates_task,
                "sort_order": sort_order,
                "is_active": True,
            },
        )


def reverse_seed_templates(apps, schema_editor) -> None:
    ChecklistTemplate = apps.get_model("checklists", "ChecklistTemplate")
    ChecklistTemplate.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("checklists", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_default_checklist_templates, reverse_code=reverse_seed_templates),
    ]
