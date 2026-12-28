"""Middleware for operational endpoints and request logging."""

import re
import time
import uuid
from collections.abc import Callable

import structlog
from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils.functional import SimpleLazyObject

from .metrics import metrics, release_connection

logger = structlog.get_logger("app.access")

type GetResponse = Callable[[HttpRequest], HttpResponse]

_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


class InternalEndpointsMiddleware:
    """Answer health checks and metrics before any other middleware runs.

    Probes and scrapers use an IP address as the host and plain HTTP, which ALLOWED_HOSTS
    and the HTTPS redirect would reject. Your proxy must not publish these paths.
    """

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response
        self.routes: dict[str, GetResponse] = {
            "/health/live/": live,
            "/health/ready/": ready,
            "/metrics": metrics,
        }

    def __call__(self, request: HttpRequest) -> HttpResponse:
        handler = self.routes.get(request.path_info, self.get_response)
        return handler(request)


def live(request: HttpRequest) -> HttpResponse:
    """The process responds. A failure means: restart it."""
    return JsonResponse({"status": "ok"})


def ready(request: HttpRequest) -> HttpResponse:
    """Dependencies respond. A failure means: stop sending traffic, but do not restart."""
    checks = {"database": _check(_ping_database), "cache": _check(_ping_cache)}
    healthy = all(checks.values())
    return JsonResponse(
        {
            "status": "ok" if healthy else "unavailable",
            "checks": {name: "ok" if passed else "failed" for name, passed in checks.items()},
        },
        status=200 if healthy else 503,
    )


def _check(probe: Callable[[], None]) -> bool:
    try:
        probe()
    except Exception:
        # Details go to the log only: they can reveal host names.
        logger.warning("health_check_failed", probe=probe.__name__, exc_info=True)
        return False
    return True


def _ping_database() -> None:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    finally:
        release_connection()


def _ping_cache() -> None:
    cache.set("health", "ok", timeout=5)
    if cache.get("health") != "ok":
        raise RuntimeError("the cache did not return the value just written")


class RequestContextMiddleware:
    """Give each request an id, add it to every log line, and write one access log line."""

    def __init__(self, get_response: GetResponse) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        # Accept only well-formed ids from clients: they end up in the logs.
        supplied = request.headers.get("X-Request-ID", "")
        request_id = supplied if _SAFE_REQUEST_ID.fullmatch(supplied) else uuid.uuid4().hex
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        started = time.perf_counter()
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        # DRF replaces the lazy user with the real one when it authenticates a token. Do not
        # evaluate a lazy one here: that could query the database just to write a log line.
        user = getattr(request, "user", None)
        user_id = None if user is None or type(user) is SimpleLazyObject else user.pk
        logger.info(
            "request_finished",
            method=request.method,
            path=request.path,  # no query string: it can contain personal data
            status=response.status_code,
            user_id=user_id and str(user_id),
            duration_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        return response
