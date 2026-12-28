"""One error format for the whole API: RFC 9457 problem details.

    {
      "type": "about:blank",
      "title": "Bad Request",
      "status": 400,
      "code": "validation_error",
      "detail": "Some fields are invalid.",
      "errors": [{"field": "email", "code": "invalid", "message": "..."}],
      "request_id": "0f8c..."
    }

Clients should branch on `code`; `detail` is for people and may change.
"""

from collections.abc import Iterator
from http import HTTPStatus
from typing import Any

import structlog
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

PROBLEM_JSON = "application/problem+json"


class Conflict(exceptions.APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current state."
    default_code = "conflict"


def problem(
    status_code: int, code: str, detail: str, errors: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    return {
        "type": "about:blank",
        "title": HTTPStatus(status_code).phrase,
        "status": status_code,
        "code": code,
        "detail": detail,
        "errors": errors or [],
        "request_id": structlog.contextvars.get_contextvars().get("request_id"),
    }


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    # DRF turns Django's Http404 and PermissionDenied into API exceptions, sets headers
    # such as Retry-After, and rolls back. Only the body needs changing.
    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # a bug: let Django log it and return a 500

    if isinstance(exc, exceptions.ValidationError):
        body = problem(
            response.status_code,
            "validation_error",
            "Some fields are invalid.",
            list(_flatten(exc.detail)),
        )
    else:
        detail = response.data.get("detail", "") if isinstance(response.data, dict) else ""
        code = getattr(detail, "code", None) or getattr(exc, "default_code", "error")
        body = problem(response.status_code, str(code), str(detail))
    response.data = body
    response.content_type = PROBLEM_JSON
    return response


def _flatten(detail: Any, path: str = "") -> Iterator[dict[str, str]]:
    """Turn DRF's nested errors into a flat list with dotted field paths."""
    if isinstance(detail, dict):
        for key, value in detail.items():
            yield from _flatten(value, f"{path}.{key}" if path else str(key))
    elif isinstance(detail, list):
        for index, item in enumerate(detail):
            nested = isinstance(item, (dict, list))
            yield from _flatten(item, f"{path}.{index}" if nested and path else path)
    else:
        yield {
            "field": path or "non_field_errors",
            "code": str(getattr(detail, "code", "invalid")),
            "message": str(detail),
        }
