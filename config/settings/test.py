"""Fast, isolated settings for the test suite. PostgreSQL is still the real thing."""

import copy

from apps.core.logging import build_logging

from .base import *
from .base import DATABASES, REST_FRAMEWORK, SIMPLE_JWT, STORAGES

SECRET_KEY = "test-key-that-is-long-enough-for-hs256-signing"  # noqa: S105
SIMPLE_JWT = {**SIMPLE_JWT, "SIGNING_KEY": SECRET_KEY}
ALLOWED_HOSTS = ["testserver", "localhost"]
FRONTEND_URL = "https://app.example.com"
TRUSTED_PROXY_COUNT = 0

# A pool would keep connections open and block dropping the test database.
DATABASES = copy.deepcopy(DATABASES)
DATABASES["default"]["OPTIONS"].pop("pool")

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}
TASKS = {"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

STORAGES = copy.deepcopy(STORAGES)
STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Throttling has its own tests, which lower these limits.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "NUM_PROXIES": 0,
    "DEFAULT_THROTTLE_RATES": dict.fromkeys(("anon", "user", "auth", "email"), "10000/min"),
}

LOGGING = build_logging(level="WARNING", json=False)
