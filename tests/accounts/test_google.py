import pytest
from google.auth.exceptions import TransportError
from google.oauth2 import id_token

from apps.accounts.models import User
from tests.factories import PASSWORD, UserFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/auth/google/"


@pytest.fixture
def google(settings, monkeypatch, client):
    """Sign in with the given claims, as if Google had signed them."""
    settings.GOOGLE_OAUTH_CLIENT_ID = "client-id"

    def post(error=None, **claims):
        def verify(credential, request, audience):
            assert audience == "client-id"
            if error:
                raise error
            return {"sub": "1", "email": "me@gmail.com", "email_verified": True, **claims}

        monkeypatch.setattr(id_token, "verify_oauth2_token", verify)
        return client.post(URL, {"credential": "token"})

    return post


def test_disabled_without_a_client_id(client):
    assert client.post(URL, {"credential": "token"}).status_code == 404


def test_first_sign_in_creates_the_account_once(google):
    assert google(name="Me", email="Me@Gmail.com").status_code == 200
    # Google addresses can change; the account id does not.
    assert google(email="renamed@gmail.com").status_code == 200
    user = User.objects.get()
    assert (user.email, user.full_name, user.is_email_verified) == ("me@gmail.com", "Me", True)
    assert not user.has_usable_password()


def test_verified_account_is_linked_and_keeps_its_password(google):
    user = UserFactory.create(email="me@gmail.com")
    assert google().status_code == 200
    user.refresh_from_db()
    assert user.google_id == "1"
    assert user.check_password(PASSWORD)


def test_password_on_an_unverified_account_is_discarded(google):
    user = UserFactory.create(email="me@gmail.com", email_verified_at=None)
    assert google().status_code == 200
    user.refresh_from_db()
    assert user.is_email_verified
    assert not user.has_usable_password()


def test_addresses_google_does_not_host_are_not_linked(google):
    user = UserFactory.create(email="me@company.com")
    assert google(email="me@company.com").status_code == 409
    assert google(email="me@company.com", hd="company.com").status_code == 200
    user.refresh_from_db()
    assert user.google_id == "1"
    assert google(email="me@company.com", hd="company.com", sub="2").status_code == 409


def test_rejected_sign_ins(google):
    UserFactory.create(email="off@gmail.com", is_active=False)
    assert google(email="off@gmail.com").status_code == 401
    assert google(email_verified=False).status_code == 401
    assert google(error=ValueError("bad signature")).status_code == 401
    assert google(error=TransportError("no network")).status_code == 503


def test_users_without_a_password_can_delete_their_account(client_for):
    user = User.objects.create_user("me@gmail.com")
    assert client_for(user).post("/api/v1/users/me/delete/", {}).status_code == 204
