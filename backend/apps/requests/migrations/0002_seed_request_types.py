from django.db import migrations

from apps.requests.schemas import INITIAL_REQUEST_TYPES


def seed_initial_request_types(apps, schema_editor) -> None:
    RequestType = apps.get_model("requests", "RequestType")
    ServiceTeam = apps.get_model("services", "ServiceTeam")
    services_by_code = {s.code: s for s in ServiceTeam.objects.all()}

    for item in INITIAL_REQUEST_TYPES:
        default_service = services_by_code[item["default_service_code"]]
        RequestType.objects.get_or_create(
            code=item["code"],
            defaults={
                "family": item["family"],
                "name": item["name"],
                "description": item["description"],
                "default_service": default_service,
                "is_incident": item["is_incident"],
                "requires_asset_return": item["requires_asset_return"],
                "tracks_payment": item["tracks_payment"],
                "tracks_access_expiration": item["tracks_access_expiration"],
                "requires_post_approval_closure": item["requires_post_approval_closure"],
                "json_schema": item["json_schema"],
                "schema_version": 1,
                "is_active": True,
            },
        )


def reverse_seed_request_types(apps, schema_editor) -> None:
    RequestType = apps.get_model("requests", "RequestType")
    RequestType.objects.filter(code__in=[i["code"] for i in INITIAL_REQUEST_TYPES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("requests", "0001_initial"),
        ("services", "0002_seed_services"),
    ]

    operations = [
        migrations.RunPython(seed_initial_request_types, reverse_code=reverse_seed_request_types),
    ]
