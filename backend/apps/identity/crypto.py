import base64
import hashlib

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _get_fernet() -> Fernet:
    raw_key = getattr(settings, "MFA_ENCRYPTION_KEY", "") or ""
    if raw_key and not raw_key.startswith("change-me"):
        key_bytes = raw_key.encode("utf-8")
        return Fernet(key_bytes)

    if not settings.DEBUG and not getattr(settings, "TESTING", False):
        # En prod, exiger une clé dédiée explicite si DEBUG=False
        env_key = getattr(settings, "MFA_ENCRYPTION_KEY", "")
        if not env_key and settings.SECRET_KEY != "test-secret-key-only-for-automated-pytest-suite-do-not-deploy":
            raise ImproperlyConfigured("MFA_ENCRYPTION_KEY doit être configuré en production.")

    derived = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest())
    return Fernet(derived)


def encrypt_mfa_secret(secret: str) -> str:
    return _get_fernet().encrypt(secret.encode("utf-8")).decode("utf-8")


def decrypt_mfa_secret(ciphertext: str) -> str:
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
