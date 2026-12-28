from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request

from apps.articles.models import Article


class IsAuthorOrReadOnly(BasePermission):
    """Anyone may read, signed-in users may create, and only the author may change."""

    def has_permission(self, request: Request, view: Any) -> bool:
        return request.method in SAFE_METHODS or request.user.is_authenticated

    def has_object_permission(self, request: Request, view: Any, obj: Article) -> bool:
        return request.method in SAFE_METHODS or obj.author_id == request.user.pk
