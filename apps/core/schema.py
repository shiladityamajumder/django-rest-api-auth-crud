"""OpenAPI additions."""

from typing import Any

_PROBLEM = {
    "type": "object",
    "required": ["type", "title", "status", "code", "detail", "errors", "request_id"],
    "properties": {
        "type": {"type": "string", "example": "about:blank"},
        "title": {"type": "string", "example": "Bad Request"},
        "status": {"type": "integer", "example": 400},
        "code": {"type": "string", "example": "validation_error"},
        "detail": {"type": "string", "example": "Some fields are invalid."},
        "errors": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["field", "code", "message"],
                "properties": {
                    "field": {"type": "string", "example": "email"},
                    "code": {"type": "string", "example": "invalid"},
                    "message": {"type": "string", "example": "Enter a valid email address."},
                },
            },
        },
        "request_id": {"type": "string", "nullable": True},
    },
}


def add_problem_responses(result: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    """Document the shared error format once instead of on every view."""
    result.setdefault("components", {}).setdefault("schemas", {})["Problem"] = _PROBLEM
    response = {
        "description": "Error",
        "content": {
            "application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"}}
        },
    }
    for operations in result.get("paths", {}).values():
        for operation in operations.values():
            operation["responses"].setdefault("4XX", response)
    return result
