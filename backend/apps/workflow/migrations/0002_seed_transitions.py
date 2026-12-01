from django.db import migrations


def seed_workflow_transitions(apps, schema_editor) -> None:
    WorkflowTransition = apps.get_model("workflow", "WorkflowTransition")

    all_requesters = ["INTERN", "OFFICE_MANAGER", "ADMIN"]
    handlers = ["OFFICE_MANAGER", "ADMIN"]

    rows = []
    # Circuit standard (§7.4)
    for role in all_requesters:
        rows.extend(
            [
                ("STANDARD", "DRAFT", "SUBMITTED", role, False, False),
                ("STANDARD", "DRAFT", "CANCELLED", role, False, False),
                ("STANDARD", "SUBMITTED", "CANCELLED", role, False, False),
                ("STANDARD", "INFO_REQUESTED", "SUBMITTED", role, False, False),
                ("STANDARD", "INFO_REQUESTED", "CANCELLED", role, False, False),
            ]
        )
    for role in handlers:
        rows.extend(
            [
                ("STANDARD", "SUBMITTED", "IN_PROGRESS", role, False, False),
                ("STANDARD", "IN_PROGRESS", "APPROVED", role, False, False),
                ("STANDARD", "IN_PROGRESS", "REJECTED", role, True, False),
                ("STANDARD", "IN_PROGRESS", "INFO_REQUESTED", role, True, False),
                ("STANDARD", "APPROVED", "CLOSED", role, False, False),
                ("STANDARD", "REJECTED", "CLOSED", role, False, False),
                ("STANDARD", "APPROVED", "CANCELLED", role, False, True),
            ]
        )

    # Circuit incidents (§7.4)
    for role in all_requesters:
        rows.extend(
            [
                ("INCIDENT", "DRAFT", "SUBMITTED", role, False, False),
                ("INCIDENT", "DRAFT", "CANCELLED", role, False, False),
                ("INCIDENT", "SUBMITTED", "CANCELLED", role, False, False),
                ("INCIDENT", "INFO_REQUESTED", "SUBMITTED", role, False, False),
                ("INCIDENT", "INFO_REQUESTED", "CANCELLED", role, False, False),
                ("INCIDENT", "RESOLVED", "CLOSED", role, False, False),
                ("INCIDENT", "RESOLVED", "IN_PROGRESS", role, True, False),
            ]
        )
    for role in handlers:
        rows.extend(
            [
                ("INCIDENT", "SUBMITTED", "IN_PROGRESS", role, False, False),
                ("INCIDENT", "IN_PROGRESS", "INFO_REQUESTED", role, True, False),
                ("INCIDENT", "IN_PROGRESS", "TRANSMITTED", role, False, False),
                ("INCIDENT", "IN_PROGRESS", "RESOLVED", role, True, False),
                ("INCIDENT", "TRANSMITTED", "RESOLVED", role, True, False),
                ("INCIDENT", "RESOLVED", "CLOSED", role, False, False),
            ]
        )

    for scope, from_s, to_s, role, req_comment, req_reason in rows:
        WorkflowTransition.objects.get_or_create(
            scope=scope,
            from_status=from_s,
            to_status=to_s,
            allowed_role_code=role,
            defaults={
                "requires_comment": req_comment,
                "requires_reason": req_reason,
                "is_active": True,
            },
        )


def reverse_seed_transitions(apps, schema_editor) -> None:
    WorkflowTransition = apps.get_model("workflow", "WorkflowTransition")
    WorkflowTransition.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("workflow", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_workflow_transitions, reverse_code=reverse_seed_transitions),
    ]
