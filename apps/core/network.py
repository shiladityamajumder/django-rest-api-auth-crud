"""Client address handling."""

from django.conf import settings
from django.http import HttpRequest


def client_ip(request: HttpRequest) -> str:
    """Return the client's address, trusting only the proxies you run.

    Each proxy appends the address it saw to X-Forwarded-For. Entries further left come
    from the client and can be forged, so count from the right.
    """
    remote = str(request.META.get("REMOTE_ADDR") or "")
    hops = settings.TRUSTED_PROXY_COUNT
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if not hops or not forwarded:
        return remote
    addresses = [part.strip() for part in forwarded.split(",")]
    return addresses[-min(hops, len(addresses))] or remote


def show_debug_toolbar(request: HttpRequest) -> bool:
    return bool(settings.DEBUG)
