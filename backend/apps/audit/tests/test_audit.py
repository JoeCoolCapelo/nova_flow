import uuid

import pytest
from django.db import connection
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.audit.services import record_audit_event, verify_audit_chain
from apps.identity.models import Role, RoleCode, User


@pytest.mark.django_db
def test_audit_chain_is_valid_and_redacts_secrets() -> None:
    e1 = record_audit_event(
        action="USER_CREATED",
        entity_type="User",
        entity_id=uuid.uuid4(),
        new_values={"email": "a@novatec.com", "password": "SuperSecretPassword123!"},
    )
    e2 = record_audit_event(
        action="AUTH_LOGIN_SUCCESS",
        entity_type="User",
        entity_id=e1.entity_id,
    )

    assert e2.previous_hash == e1.row_hash
    assert e1.new_values == {"email": "a@novatec.com", "password": "[REDACTED]"}

    is_valid, count, broken_id = verify_audit_chain()
    assert is_valid is True
    assert count == 2
    assert broken_id is None


@pytest.mark.django_db
def test_audit_log_blocks_orm_update_and_delete() -> None:
    entry = record_audit_event(action="TEST_EVENT", entity_type="System")

    entry.action = "TAMPERED"
    with pytest.raises(PermissionError):
        entry.save()

    with pytest.raises(PermissionError):
        entry.delete()


@pytest.mark.django_db
def test_audit_chain_detects_raw_sql_tampering() -> None:
    record_audit_event(action="EVT_1", entity_type="System")
    e2 = record_audit_event(action="EVT_2", entity_type="System")

    if connection.vendor == "sqlite":
        with connection.cursor() as cursor:
            cursor.execute("UPDATE audit_logs SET action = 'TAMPERED' WHERE id = %s", [e2.id])
        is_valid, _, broken_id = verify_audit_chain()
        assert is_valid is False
        assert broken_id == e2.id


@pytest.mark.django_db
def test_audit_api_access_control_by_role() -> None:
    intern_role = Role.objects.get(code=RoleCode.INTERN)
    om_role = Role.objects.get(code=RoleCode.OFFICE_MANAGER)
    admin_role = Role.objects.get(code=RoleCode.ADMIN)

    intern = User.objects.create_user(
        email="stagiaire@novatec.com",
        password="StrongPassword!1234",
        role=intern_role,
        first_name="Jean",
        last_name="Stagiaire",
        force_password_change=False,
    )
    om = User.objects.create_user(
        email="om@novatec.com",
        password="StrongPassword!1234",
        role=om_role,
        first_name="Eva",
        last_name="OM",
        force_password_change=False,
    )
    admin = User.objects.create_user(
        email="admin@novatec.com",
        password="StrongPassword!1234",
        role=admin_role,
        first_name="Marc",
        last_name="Admin",
        force_password_change=False,
    )

    record_audit_event(action="OM_ACTION", entity_type="Request", actor_id=om.id, actor_role="OFFICE_MANAGER")
    record_audit_event(action="ADMIN_ACTION", entity_type="User", actor_id=admin.id, actor_role="ADMIN")

    client = APIClient()

    # Stagiaire -> 403
    client.force_authenticate(user=intern)
    assert client.get("/api/v1/audit-logs/").status_code == 403
    assert client.get("/api/v1/audit-logs/verify-chain/").status_code == 403

    # OM -> ne voit que ses propres actions, et 403 sur verify-chain
    client.force_authenticate(user=om)
    res_om = client.get("/api/v1/audit-logs/")
    assert res_om.status_code == 200
    assert res_om.json()["count"] == 1
    assert res_om.json()["results"][0]["action"] == "OM_ACTION"
    assert client.get("/api/v1/audit-logs/verify-chain/").status_code == 403

    # Admin -> voit tout et peut vérifier la chaîne
    client.force_authenticate(user=admin)
    res_admin = client.get("/api/v1/audit-logs/")
    assert res_admin.status_code == 200
    assert res_admin.json()["count"] == 2
    res_verify = client.get("/api/v1/audit-logs/verify-chain/")
    assert res_verify.status_code == 200
    assert res_verify.json()["valid"] is True
