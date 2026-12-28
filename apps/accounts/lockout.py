"""Glue between django-axes, which counts failed sign-ins, and this project."""

from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse

from apps.core.views import problem_response

from .models import UserManager


def get_username(request: HttpRequest | None, credentials: dict[str, Any] | None = None) -> str:
    """Count `A@x.com` and `a@x.com` as one account."""
    return UserManager.normalize_email((credentials or {}).get("username"))


def lockout_response(
    request: HttpRequest, response: HttpResponse | None, credentials: dict[str, Any] | None
) -> HttpResponse:
    locked = problem_response(429, "account_locked", "Too many failed attempts. Try again later.")
    locked["Retry-After"] = str(int(settings.AXES_COOLOFF_TIME.total_seconds()))
    return locked
