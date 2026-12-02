import os

from .base import *  # noqa: F403

DEBUG = False
TESTING = True
SECRET_KEY = "test-secret-key-only-for-automated-pytest-suite-do-not-deploy"  # noqa: S105

# Utilise PostgreSQL en CI/Docker si USE_POSTGRES_IN_TESTS=1, sinon SQLite in-memory pour tests unitaires rapides
if os.environ.get("USE_POSTGRES_IN_TESTS") != "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CLAMAV_ENABLED = False
AUTH_COOKIE_SECURE = False

# Allège le coût Argon2id uniquement pendant les tests automatisés
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "anon": "10000/minute",
    "user": "10000/minute",
    "login": "10000/minute",
}
