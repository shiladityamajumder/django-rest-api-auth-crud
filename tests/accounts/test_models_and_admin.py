import pytest
from django.db import IntegrityError

from apps.accounts.models import User
from tests.factories import PASSWORD, UserFactory

pytestmark = pytest.mark.django_db


def test_database_refuses_uppercase_addresses(user):
    with pytest.raises(IntegrityError):
        User.objects.filter(pk=user.pk).update(email="Upper@example.com")


def test_email_is_required():
    with pytest.raises(ValueError, match="required"):
        User.objects.create_user("  ")


@pytest.fixture
def admin(client):
    user = User.objects.create_superuser("Admin@Example.com", PASSWORD)
    client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def test_superuser_is_ready_to_use():
    user = User.objects.create_superuser("Admin@Example.com", PASSWORD)
    assert str(user) == "admin@example.com"
    assert user.is_staff
    assert user.is_email_verified


@pytest.mark.parametrize("path", ["", "accounts/user/", "accounts/user/add/", "articles/article/"])
def test_admin_pages_load(admin, path):
    assert admin.get(f"/admin/{path}").status_code == 200


def test_admin_adds_and_edits_users(admin):
    form = {
        "email": "Person@Example.com",
        "usable_password": "true",
        "password1": PASSWORD,
        "password2": PASSWORD,
    }
    response = admin.post("/admin/accounts/user/add/", form, format="multipart")
    assert response.status_code == 302
    person = User.objects.get(email="person@example.com")

    # Users without a Google id must not clash with each other when saved.
    UserFactory.create()
    url = f"/admin/accounts/user/{person.pk}/change/"
    form = {"email": "Renamed@Example.com", "full_name": "Person", "is_active": "on"}
    assert admin.post(url, form, format="multipart").status_code == 302
    person.refresh_from_db()
    assert person.email == "renamed@example.com"
    assert person.google_id is None
