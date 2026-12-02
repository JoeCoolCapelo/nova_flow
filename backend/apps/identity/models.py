import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class RoleCode(models.TextChoices):
    INTERN = "INTERN", "Stagiaire"
    OFFICE_MANAGER = "OFFICE_MANAGER", "Office Manager"
    ADMIN = "ADMIN", "Administrateur"


class Role(models.Model):
    """Rôles applicatifs initiaux (Stagiaire, Office Manager, Administrateur)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=32, unique=True, choices=RoleCode.choices)
    name = models.CharField(max_length=64)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "roles"
        ordering = ["code"]

    def __str__(self) -> str:
        return self.name


class UserManager(BaseUserManager["User"]):
    def create_user(
        self,
        email: str,
        password: str | None = None,
        *,
        role: Role,
        first_name: str = "",
        last_name: str = "",
        **extra_fields,
    ) -> "User":
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        normalized_email = self.normalize_email(email).strip().lower()
        user = self.model(
            email=normalized_email,
            role=role,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        *,
        first_name: str = "Admin",
        last_name: str = "Novatec",
        **extra_fields,
    ) -> "User":
        admin_role, _ = Role.objects.get_or_create(
            code=RoleCode.ADMIN,
            defaults={"name": "Administrateur", "description": "Administrateur plateforme"},
        )
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("force_password_change", False)
        return self.create_user(
            email=email,
            password=password,
            role=admin_role,
            first_name=first_name,
            last_name=last_name,
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):
    """Utilisateur authentifié avec identifiant UUID, MFA TOTP et révocation instantanée."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=254)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=32, blank=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="users")

    is_active = models.BooleanField(default=True, db_index=True)
    is_read_only = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    force_password_change = models.BooleanField(default=True)

    mfa_enabled = models.BooleanField(default=False)
    mfa_secret_encrypted = models.TextField(blank=True)

    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    token_version = models.PositiveIntegerField(default=1)
    last_activity_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        db_table = "users"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["role", "is_active"], name="users_role_active_idx"),
        ]

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def requires_mfa(self) -> bool:
        return self.role.code in {RoleCode.OFFICE_MANAGER, RoleCode.ADMIN}

    def __str__(self) -> str:
        return f"{self.email} ({self.role.code})"


class UserSession(models.Model):
    """Session utilisateur traçable pour rotation refresh token, révocation et timeout 30 min."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    refresh_jti = models.CharField(max_length=64, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    last_activity_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_sessions"
        indexes = [
            models.Index(fields=["user", "revoked_at"], name="sessions_user_revoked_idx"),
        ]

    def __str__(self) -> str:
        return f"Session {self.id} ({self.user_id})"

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None


class TokenPurpose(models.TextChoices):
    INVITATION = "INVITATION", "Invitation"
    PASSWORD_RESET = "PASSWORD_RESET", "Réinitialisation mot de passe"


class OneTimeToken(models.Model):
    """Jeton à usage unique (hashé SHA-256 en base) pour invitation (48h) ou reset (30m)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="one_time_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    purpose = models.CharField(max_length=32, choices=TokenPurpose.choices)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "one_time_tokens"
        indexes = [
            models.Index(fields=["user", "purpose", "used_at"], name="ott_user_purpose_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.purpose} ({self.user_id})"
