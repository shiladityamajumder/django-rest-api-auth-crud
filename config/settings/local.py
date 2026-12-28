"""Development on your own machine. Never use these settings on a server."""

import copy

from apps.core.logging import build_logging

from .base import *
from .base import INSTALLED_APPS, MIDDLEWARE, SIMPLE_JWT, STORAGES, env

DEBUG = True
SECRET_KEY = "local-development-key-that-is-not-a-secret"  # noqa: S105
SIMPLE_JWT = {**SIMPLE_JWT, "SIGNING_KEY": SECRET_KEY}
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
INTERNAL_IPS = ["127.0.0.1"]
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:3000"])

INSTALLED_APPS = [*INSTALLED_APPS, "debug_toolbar"]
# runserver serves static files itself, without collecting them first.
MIDDLEWARE = [
    "debug_toolbar.middleware.DebugToolbarMiddleware"
    if name == "whitenoise.middleware.WhiteNoiseMiddleware"
    else name
    for name in MIDDLEWARE
]
# Compose reaches the app through Docker's gateway, which is not in INTERNAL_IPS.
DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": "apps.core.network.show_debug_toolbar",
    "SHOW_COLLAPSED": True,  # open, it covers buttons in the API docs
}

# Print emails to the terminal unless a mail server such as Mailpit is configured.
if not env.str("SMTP_HOST", default=""):
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}

STORAGES = copy.deepcopy(STORAGES)
STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"

LOGGING = build_logging(level=env.str("LOG_LEVEL", default="INFO"), json=False)
