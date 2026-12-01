from django.db import migrations


def seed_reminder_rules(apps, schema_editor) -> None:
    ReminderRule = apps.get_model("notifications", "ReminderRule")
    rules = [
        ("INFO_REQUESTED", "INTERN", 2, "BUSINESS_DAYS", None, "", 3),
        ("SUBMITTED_UNCLAIMED", "OFFICE_MANAGER", 2, "BUSINESS_DAYS", 5, "ADMIN", 3),
        ("IN_PROGRESS_STALE", "OFFICE_MANAGER", 5, "BUSINESS_DAYS", None, "", 3),
        ("BLOCKING_INCIDENT_UNCLAIMED", "OFFICE_MANAGER", 2, "BUSINESS_HOURS", 4, "ADMIN", 3),
        ("TRANSMITTED_NO_FEEDBACK", "OFFICE_MANAGER", 2, "BUSINESS_DAYS", None, "", 3),
        ("INCIDENT_RESOLVED", "INTERN", 3, "BUSINESS_DAYS", None, "", 3),
        ("TASK_DUE", "OFFICE_MANAGER", 2, "CALENDAR_DAYS", None, "", 3),
        ("INTERNSHIP_ENDING", "OFFICE_MANAGER", 30, "CALENDAR_DAYS", None, "", 3),
        ("CONVENTION_RENEWAL", "OFFICE_MANAGER", 15, "CALENDAR_DAYS", None, "", 3),
    ]
    for code, role, delay, unit, esc_val, esc_role, max_rem in rules:
        ReminderRule.objects.get_or_create(
            event_code=code,
            defaults={
                "recipient_role": role,
                "delay_value": delay,
                "delay_unit": unit,
                "escalate_after_value": esc_val,
                "escalate_to_role": esc_role,
                "max_reminders": max_rem,
                "is_active": True,
            },
        )


def reverse_seed(apps, schema_editor) -> None:
    ReminderRule = apps.get_model("notifications", "ReminderRule")
    ReminderRule.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_reminder_rules, reverse_code=reverse_seed),
    ]
