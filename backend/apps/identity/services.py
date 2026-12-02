import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta

import pyotp
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpRequest
from django.utils import timezone
from rest_framework import exceptions
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.audit.services import record_audit_event
from apps.identity.crypto import decrypt_mfa_secret, encrypt_mfa_secret
from apps.identity.models import OneTimeToken, Role, RoleCode, TokenPurpose, User, UserSession

CHALLENGE_TTL_SECONDS = 300
INVITATION_TTL = timedelta(hours=48)
PASSWORD_RESET_TTL = timedelta(minutes=30)
MIN_ACTIVE_ADMINS = 2


class AuthenticationLockoutError(exceptions.APIException):
    status_code = 423
    default_detail = "Compte temporairement verrouillé suite à plusieurs tentatives échouées."
    default_code = "account_locked"


class BusinessRuleError(exceptions.ValidationError):
    pass


@dataclass(frozen=True)
class TokenPair:
    access: str
    refresh: str
    session: UserSession


@dataclass(frozen=True)
class LoginOutcome:
    status: str  # "authenticated" | "mfa_required" | "mfa_setup_required"
    user: User
    tokens: TokenPair | None = None
    challenge_token: str | None = None


def get_client_ip(request: HttpRequest) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()[:45]
    remote = request.META.get("REMOTE_ADDR")
    return remote[:45] if remote else None


def get_user_agent(request: HttpRequest) -> str:
    return (request.META.get("HTTP_USER_AGENT") or "")[:512]


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _lockout_duration(failed_attempts: int) -> timedelta:
    if failed_attempts <= 5:
        return timedelta(minutes=5)
    if failed_attempts == 6:
        return timedelta(minutes=15)
    if failed_attempts == 7:
        return timedelta(minutes=30)
    return timedelta(minutes=60)


def _issue_challenge_token(user: User, purpose: str) -> str:
    signer = signing.TimestampSigner(salt=f"novatec-mfa-{purpose}")
    payload = f"{user.id}:{user.token_version}"
    return signer.sign(payload)


def verify_challenge_token(challenge_token: str, purpose: str) -> User:
    signer = signing.TimestampSigner(salt=f"novatec-mfa-{purpose}")
    try:
        unsigned = signer.unsign(challenge_token, max_age=CHALLENGE_TTL_SECONDS)
        user_id_str, token_version_str = unsigned.split(":", 1)
        user = User.objects.select_related("role").filter(id=user_id_str, is_active=True).first()
    except (signing.BadSignature, signing.SignatureExpired, ValueError) as exc:
        raise exceptions.AuthenticationFailed("Jeton MFA temporaire invalide ou expiré.") from exc

    if user is None or str(user.token_version) != token_version_str:
        raise exceptions.AuthenticationFailed("Jeton MFA temporaire invalidé.")
    return user


def issue_session_tokens(
    *,
    user: User,
    ip_address: str | None,
    user_agent: str,
) -> TokenPair:
    now = timezone.now()
    refresh_lifetime = settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
    session_id = uuid.uuid4()

    refresh = RefreshToken.for_user(user)
    refresh["session_id"] = str(session_id)
    refresh["token_version"] = user.token_version
    refresh["role"] = user.role.code

    access = refresh.access_token
    access["session_id"] = str(session_id)
    access["token_version"] = user.token_version
    access["role"] = user.role.code

    session = UserSession.objects.create(
        id=session_id,
        user=user,
        refresh_jti=str(refresh["jti"]),
        ip_address=ip_address,
        user_agent=user_agent,
        last_activity_at=now,
        expires_at=now + refresh_lifetime,
    )
    User.objects.filter(id=user.id).update(last_activity_at=now)
    return TokenPair(access=str(access), refresh=str(refresh), session=session)


def revoke_all_user_sessions(
    *,
    user: User,
    actor_id: uuid.UUID | None = None,
    actor_role: str = "",
    reason: str = "SESSION_REVOKED",
    ip_address: str | None = None,
) -> None:
    now = timezone.now()
    with transaction.atomic():
        UserSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=now)
        User.objects.filter(id=user.id).update(token_version=user.token_version + 1)
        user.token_version += 1

    record_audit_event(
        action=reason,
        entity_type="User",
        entity_id=user.id,
        actor_id=actor_id or user.id,
        actor_role=actor_role or user.role.code,
        new_values={"token_version": user.token_version},
        ip_address=ip_address,
    )


def authenticate_credentials(
    *,
    email: str,
    password: str,
    ip_address: str | None,
    user_agent: str,
) -> LoginOutcome:
    normalized_email = email.strip().lower()
    user = User.objects.select_related("role").filter(email=normalized_email).first()
    now = timezone.now()

    if user is not None and user.locked_until and user.locked_until > now:
        record_audit_event(
            action="AUTH_LOGIN_LOCKED_ATTEMPT",
            entity_type="User",
            entity_id=user.id,
            actor_id=user.id,
            actor_role=user.role.code,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        raise AuthenticationLockoutError()

    if user is None or not user.is_active or not user.check_password(password):
        if user is not None:
            attempts = user.failed_login_attempts + 1
            locked_until = now + _lockout_duration(attempts) if attempts >= 5 else None
            User.objects.filter(id=user.id).update(
                failed_login_attempts=attempts,
                locked_until=locked_until,
            )
            record_audit_event(
                action="AUTH_ACCOUNT_LOCKED" if attempts >= 5 else "AUTH_LOGIN_FAILED",
                entity_type="User",
                entity_id=user.id,
                actor_id=user.id,
                actor_role=user.role.code,
                new_values={"failed_attempts": attempts},
                ip_address=ip_address,
                user_agent=user_agent,
            )
        else:
            record_audit_event(
                action="AUTH_LOGIN_FAILED",
                entity_type="User",
                new_values={"email_hash": _hash_token(normalized_email)[:16]},
                ip_address=ip_address,
                user_agent=user_agent,
            )
        raise exceptions.AuthenticationFailed("Identifiants invalides.")

    if user.failed_login_attempts or user.locked_until:
        User.objects.filter(id=user.id).update(failed_login_attempts=0, locked_until=None)
        user.failed_login_attempts = 0
        user.locked_until = None

    if user.requires_mfa:
        if not user.mfa_enabled:
            return LoginOutcome(
                status="mfa_setup_required",
                user=user,
                challenge_token=_issue_challenge_token(user, "setup"),
            )
        return LoginOutcome(
            status="mfa_required",
            user=user,
            challenge_token=_issue_challenge_token(user, "verify"),
        )

    tokens = issue_session_tokens(user=user, ip_address=ip_address, user_agent=user_agent)
    record_audit_event(
        action="AUTH_LOGIN_SUCCESS",
        entity_type="User",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=user.role.code,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return LoginOutcome(status="authenticated", user=user, tokens=tokens)


def initiate_mfa_setup(*, challenge_token: str) -> tuple[User, str, str]:
    user = verify_challenge_token(challenge_token, "setup")
    if user.mfa_enabled:
        raise BusinessRuleError({"detail": "La MFA est déjà activée sur ce compte."})
    secret = pyotp.random_base32()
    user.mfa_secret_encrypted = encrypt_mfa_secret(secret)
    user.save(update_fields=["mfa_secret_encrypted", "updated_at"])
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(name=user.email, issuer_name="NOVATEC FLOW")
    return user, secret, provisioning_uri


def confirm_mfa_setup_and_login(
    *,
    challenge_token: str,
    code: str,
    ip_address: str | None,
    user_agent: str,
) -> TokenPair:
    user = verify_challenge_token(challenge_token, "setup")
    if not user.mfa_secret_encrypted:
        raise BusinessRuleError({"detail": "Initialisation MFA requise avant validation."})
    secret = decrypt_mfa_secret(user.mfa_secret_encrypted)
    if not pyotp.TOTP(secret).verify(code.strip(), valid_window=1):
        record_audit_event(
            action="AUTH_MFA_SETUP_FAILED",
            entity_type="User",
            entity_id=user.id,
            actor_id=user.id,
            actor_role=user.role.code,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        raise exceptions.AuthenticationFailed("Code TOTP invalide.")

    user.mfa_enabled = True
    user.save(update_fields=["mfa_enabled", "updated_at"])
    tokens = issue_session_tokens(user=user, ip_address=ip_address, user_agent=user_agent)
    record_audit_event(
        action="MFA_ENABLED",
        entity_type="User",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=user.role.code,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return tokens


def verify_mfa_and_login(
    *,
    challenge_token: str,
    code: str,
    ip_address: str | None,
    user_agent: str,
) -> TokenPair:
    user = verify_challenge_token(challenge_token, "verify")
    if not user.mfa_enabled or not user.mfa_secret_encrypted:
        raise exceptions.AuthenticationFailed("MFA non configurée sur ce compte.")
    secret = decrypt_mfa_secret(user.mfa_secret_encrypted)
    if not pyotp.TOTP(secret).verify(code.strip(), valid_window=1):
        record_audit_event(
            action="AUTH_MFA_FAILED",
            entity_type="User",
            entity_id=user.id,
            actor_id=user.id,
            actor_role=user.role.code,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        raise exceptions.AuthenticationFailed("Code TOTP invalide.")

    tokens = issue_session_tokens(user=user, ip_address=ip_address, user_agent=user_agent)
    record_audit_event(
        action="AUTH_LOGIN_SUCCESS",
        entity_type="User",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=user.role.code,
        new_values={"mfa": True},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return tokens


def rotate_refresh_token(
    *,
    raw_refresh: str,
    ip_address: str | None,
    user_agent: str,
) -> TokenPair:
    try:
        old_refresh = RefreshToken(raw_refresh)
    except TokenError as exc:
        raise exceptions.AuthenticationFailed("Refresh token invalide ou expiré.") from exc

    user_id = old_refresh.get("user_id")
    session_id = old_refresh.get("session_id")
    old_jti = str(old_refresh.get("jti"))
    token_version = old_refresh.get("token_version")

    user = User.objects.select_related("role").filter(id=user_id, is_active=True).first()
    if user is None or user.token_version != token_version:
        raise exceptions.AuthenticationFailed("Compte inactif ou jeton révoqué.")

    replay_detected = False
    with transaction.atomic():
        session = UserSession.objects.select_for_update().filter(id=session_id, user=user).first()
        if session is None or session.revoked_at is not None:
            raise exceptions.AuthenticationFailed("Session révoquée.")

        # Détection de rejeu d'un refresh token déjà roté -> révocation totale hors transaction rollback
        if session.refresh_jti != old_jti:
            replay_detected = True
        else:
            now = timezone.now()
            if session.expires_at <= now:
                session.revoked_at = now
                session.save(update_fields=["revoked_at"])
                raise exceptions.AuthenticationFailed("Session expirée.")

            inactivity_limit = timedelta(minutes=settings.AUTH_INACTIVITY_TIMEOUT_MINUTES)
            if now - session.last_activity_at > inactivity_limit:
                session.revoked_at = now
                session.save(update_fields=["revoked_at"])
                raise exceptions.AuthenticationFailed("Session expirée par inactivité.")

            new_refresh = RefreshToken.for_user(user)
            new_refresh["session_id"] = str(session.id)
            new_refresh["token_version"] = user.token_version
            new_refresh["role"] = user.role.code

            new_access: AccessToken = new_refresh.access_token
            new_access["session_id"] = str(session.id)
            new_access["token_version"] = user.token_version
            new_access["role"] = user.role.code

            session.refresh_jti = str(new_refresh["jti"])
            session.last_activity_at = now
            session.expires_at = now + settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"]
            session.ip_address = ip_address
            session.user_agent = user_agent
            session.save(
                update_fields=["refresh_jti", "last_activity_at", "expires_at", "ip_address", "user_agent"]
            )

    if replay_detected:
        revoke_all_user_sessions(
            user=user,
            reason="AUTH_REFRESH_REPLAY_DETECTED",
            ip_address=ip_address,
        )
        raise exceptions.AuthenticationFailed("Réutilisation suspecte de jeton détectée.")

    return TokenPair(access=str(new_access), refresh=str(new_refresh), session=session)


def logout_session(
    *,
    user: User,
    session: UserSession | None,
    ip_address: str | None,
) -> None:
    if session is not None and session.revoked_at is None:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])

    record_audit_event(
        action="AUTH_LOGOUT",
        entity_type="User",
        entity_id=user.id,
        actor_id=user.id,
        actor_role=user.role.code,
        ip_address=ip_address,
    )


def create_one_time_token(*, user: User, purpose: str) -> str:
    """Génère un jeton aléatoire à usage unique (48h invitation, 30m reset) et stocke son hash."""
    ttl = INVITATION_TTL if purpose == TokenPurpose.INVITATION else PASSWORD_RESET_TTL
    raw_token = secrets.token_urlsafe(32)
    now = timezone.now()
    with transaction.atomic():
        OneTimeToken.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(used_at=now)
        OneTimeToken.objects.create(
            user=user,
            token_hash=_hash_token(raw_token),
            purpose=purpose,
            expires_at=now + ttl,
        )
    return raw_token


def _validate_and_set_password(user: User, new_password: str) -> None:
    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise BusinessRuleError({"password": list(exc.messages)}) from exc
    user.set_password(new_password)
    user.force_password_change = False
    user.failed_login_attempts = 0
    user.locked_until = None


def consume_one_time_token(
    *,
    raw_token: str,
    purpose: str,
    new_password: str,
    ip_address: str | None,
) -> User:
    token_hash = _hash_token(raw_token.strip())
    now = timezone.now()
    with transaction.atomic():
        ott = (
            OneTimeToken.objects.select_for_update()
            .select_related("user", "user__role")
            .filter(
                token_hash=token_hash,
                purpose=purpose,
                used_at__isnull=True,
                expires_at__gt=now,
            )
            .first()
        )
        if ott is None or not ott.user.is_active:
            raise BusinessRuleError({"token": "Lien invalide ou expiré."})

        user = ott.user
        _validate_and_set_password(user, new_password)
        user.save(
            update_fields=[
                "password",
                "force_password_change",
                "failed_login_attempts",
                "locked_until",
                "updated_at",
            ]
        )
        ott.used_at = now
        ott.save(update_fields=["used_at"])
        revoke_all_user_sessions(
            user=user,
            actor_id=user.id,
            actor_role=user.role.code,
            reason=f"AUTH_{purpose}_CONSUMED",
            ip_address=ip_address,
        )
    return user


def change_user_password(
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: str | None,
) -> None:
    if not user.check_password(current_password):
        raise BusinessRuleError({"current_password": "Mot de passe actuel incorrect."})

    with transaction.atomic():
        _validate_and_set_password(user, new_password)
        user.save(
            update_fields=[
                "password",
                "force_password_change",
                "failed_login_attempts",
                "locked_until",
                "updated_at",
            ]
        )
        revoke_all_user_sessions(
            user=user,
            actor_id=user.id,
            actor_role=user.role.code,
            reason="AUTH_PASSWORD_CHANGED",
            ip_address=ip_address,
        )


def _assert_minimum_active_admins_remain(excluding_user_id: uuid.UUID) -> None:
    """Garantit qu'il reste toujours au moins 2 Administrateurs actifs (RG-05)."""
    remaining_admins = (
        User.objects.select_for_update()
        .filter(role__code=RoleCode.ADMIN, is_active=True)
        .exclude(id=excluding_user_id)
        .count()
    )
    if remaining_admins < MIN_ACTIVE_ADMINS:
        raise BusinessRuleError(
            {"detail": "Il doit toujours rester au moins deux administrateurs actifs (RG-05)."}
        )


def create_managed_user(
    *,
    actor: User,
    email: str,
    first_name: str,
    last_name: str,
    phone: str,
    role_code: str,
    ip_address: str | None,
) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    if User.objects.filter(email=normalized_email).exists():
        raise BusinessRuleError({"email": "Un compte existe déjà avec cette adresse email."})

    role = Role.objects.filter(code=role_code).first()
    if role is None:
        raise BusinessRuleError({"role_code": "Rôle invalide."})

    with transaction.atomic():
        user = User.objects.create_user(
            email=normalized_email,
            password=None,
            role=role,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            force_password_change=True,
        )
        invitation_token = create_one_time_token(user=user, purpose=TokenPurpose.INVITATION)
        record_audit_event(
            action="USER_CREATED",
            entity_type="User",
            entity_id=user.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            new_values={"email": user.email, "role": role.code},
            ip_address=ip_address,
        )
    return user, invitation_token


def update_managed_user(
    *,
    actor: User,
    target: User,
    first_name: str | None = None,
    last_name: str | None = None,
    phone: str | None = None,
    role_code: str | None = None,
    ip_address: str | None = None,
) -> User:
    with transaction.atomic():
        locked_target = User.objects.select_for_update().select_related("role").get(id=target.id)
        old_values = {
            "first_name": locked_target.first_name,
            "last_name": locked_target.last_name,
            "phone": locked_target.phone,
            "role": locked_target.role.code,
        }

        if role_code is not None and role_code != locked_target.role.code:
            if actor.id == locked_target.id:
                raise BusinessRuleError(
                    {"role_code": "Un administrateur ne peut pas modifier son propre rôle (RG-05)."}
                )
            new_role = Role.objects.filter(code=role_code).first()
            if new_role is None:
                raise BusinessRuleError({"role_code": "Rôle invalide."})

            if locked_target.role.code == RoleCode.ADMIN and locked_target.is_active:
                _assert_minimum_active_admins_remain(excluding_user_id=locked_target.id)

            locked_target.role = new_role

        if first_name is not None:
            locked_target.first_name = first_name.strip()
        if last_name is not None:
            locked_target.last_name = last_name.strip()
        if phone is not None:
            locked_target.phone = phone.strip()

        locked_target.save()

        new_values = {
            "first_name": locked_target.first_name,
            "last_name": locked_target.last_name,
            "phone": locked_target.phone,
            "role": locked_target.role.code,
        }

        if old_values["role"] != new_values["role"]:
            revoke_all_user_sessions(
                user=locked_target,
                actor_id=actor.id,
                actor_role=actor.role.code,
                reason="USER_ROLE_CHANGED",
                ip_address=ip_address,
            )

        record_audit_event(
            action="USER_UPDATED",
            entity_type="User",
            entity_id=locked_target.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
        )
    return locked_target


def deactivate_managed_user(
    *,
    actor: User,
    target: User,
    ip_address: str | None = None,
) -> User:
    with transaction.atomic():
        locked_target = User.objects.select_for_update().select_related("role").get(id=target.id)
        if actor.id == locked_target.id:
            raise BusinessRuleError({"detail": "Un administrateur ne peut pas se désactiver lui-même."})

        if locked_target.role.code == RoleCode.ADMIN and locked_target.is_active:
            _assert_minimum_active_admins_remain(excluding_user_id=locked_target.id)

        if not locked_target.is_active:
            return locked_target

        locked_target.is_active = False
        locked_target.save(update_fields=["is_active", "updated_at"])

        revoke_all_user_sessions(
            user=locked_target,
            actor_id=actor.id,
            actor_role=actor.role.code,
            reason="USER_DEACTIVATED",
            ip_address=ip_address,
        )
        record_audit_event(
            action="USER_DEACTIVATED",
            entity_type="User",
            entity_id=locked_target.id,
            actor_id=actor.id,
            actor_role=actor.role.code,
            old_values={"is_active": True},
            new_values={"is_active": False},
            ip_address=ip_address,
        )
    return locked_target
