from collections.abc import Callable, Iterator

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.models import User
from tests.factories import UserFactory


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    """Throttle counters live in the cache and must not leak between tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client() -> APIClient:
    """An anonymous API client that reports server errors as 500 responses."""
    return APIClient(raise_request_exception=False)


@pytest.fixture
def user(db: None) -> User:
    return UserFactory.create()


@pytest.fixture
def client_for() -> Callable[[User], APIClient]:
    """Build a client signed in as the given user, without going through the login view."""

    def build(user: User) -> APIClient:
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user)
        return client

    return build
