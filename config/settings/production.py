"""Production. Refuses to start if a required setting is missing or unsafe."""

import copy

import sentry_sdk
from django.core.exceptions import ImproperlyConfigured

from .base import *
from .base import ALLOWED_HOSTS, FRONTEND_URL, SECRET_KEY, STORAGES, env

if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to at least 50 random characters")
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must list your host names")
if not FRONTEND_URL.startswith("https://"):
    raise ImproperlyConfigured("FRONTEND_URL must be an https:// address")
for _name in ("DATABASE_URL", "REDIS_URL"):
    if not env.str(_name, default=""):
        raise ImproperlyConfigured(f"{_name} must be set")

API_DOCS_ENABLED = env.bool("API_DOCS_ENABLED", default=False)

# --- HTTPS --------------------------------------------------------------------
# Your proxy must set this header itself and discard any value sent by the client.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS", default=[f"https://{host.lstrip('.')}" for host in ALLOWED_HOSTS]
)
# Start low: browsers remember this, so a mistake cannot be undone for that long.
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=3600)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)

# --- Uploaded files -----------------------------------------------------------
# Needs the "s3" extra. Works with any S3-compatible service.
if _bucket := env.str("S3_BUCKET", default=""):
    STORAGES = copy.deepcopy(STORAGES)
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": _bucket,
            "region_name": env.str("S3_REGION", default="") or None,
            "endpoint_url": env.str("S3_ENDPOINT_URL", default="") or None,
            "default_acl": None,
            "querystring_auth": True,
            "file_overwrite": False,
        },
    }

# --- Error tracking -----------------------------------------------------------
if _dsn := env.str("SENTRY_DSN", default=""):
    sentry_sdk.init(
        dsn=_dsn,
        environment=env.str("SENTRY_ENVIRONMENT", default="production"),
        release=env.str("RELEASE", default="") or None,
        traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.0),
        # Keep personal data and passwords out of error reports.
        data_collection={"user_info": False, "http_bodies": [], "stack_frame_variables": False},
    )
