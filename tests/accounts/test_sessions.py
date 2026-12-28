from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.accounts import tokens
from apps.accounts.models import User
from tests.factories import PASSWORD, ArticleFactory, UserFactory

pytestmark = pytest.mark.django_db

LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/refresh/"
ME = "/api/v1/users/me/"


def sign_in(user):
    response = APIClient().post(LOGIN, {"email": user.email, "password": PASSWORD})
    assert response.status_code == 200, response.json()
    return response.json()


def bearer(access):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


def refresh(token):
    return APIClient(raise_request_exception=False).post(REFRESH, {"refresh": token})


def test_access_token_opens_private_endpoints(user):
    assert bearer(sign_in(user)["access"]).get(ME).json()["email"] == user.email
    user.refresh_from_db()
    assert user.last_login is not None


def test_missing_and_bad_tokens(client):
    assert client.get(ME).status_code == 401
    response = bearer("nonsense").get(ME)
    assert response.status_code == 401
    assert response["Content-Type"] == "application/problem+json"
    assert "WWW-Authenticate" in response


def test_wrong_password_and_unknown_user_look_the_same(client, user):
    wrong = client.post(LOGIN, {"email": user.email, "password": "wrong"})
    unknown = client.post(LOGIN, {"email": "nobody@example.com", "password": "wrong"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["code"] == unknown.json()["code"] == "invalid_credentials"


def test_inactive_users_are_shut_out(user):
    pair = sign_in(user)
    User.objects.update(is_active=False)
    body = {"email": user.email, "password": PASSWORD}
    assert APIClient().post(LOGIN, body).status_code == 401
    assert bearer(pair["access"]).get(ME).status_code == 401
    assert refresh(pair["refresh"]).status_code == 401


def test_repeated_failures_lock_the_account(client, user):
    # Changing the letter case must not give extra attempts.
    for email in [user.email, user.email.upper()] * 3:
        response = client.post(LOGIN, {"email": email, "password": "wrong"})
    assert response.status_code == 429
    assert response.json()["code"] == "account_locked"
    assert int(response["Retry-After"]) == 900
    correct = {"email": user.email, "password": PASSWORD}
    assert client.post(LOGIN, correct).status_code == 429
    # Others, and the owner from another address, are not affected.
    assert client.post(LOGIN, correct, REMOTE_ADDR="10.0.0.9").status_code == 200


def test_signing_in_clears_earlier_failures(client, user):
    for _ in range(2):
        for _ in range(4):
            client.post(LOGIN, {"email": user.email, "password": "wrong"})
        assert client.post(LOGIN, {"email": user.email, "password": PASSWORD}).status_code == 200


def test_admin_login_is_locked_too(client, user):
    form = {"username": user.email, "password": "wrong"}
    for _ in range(5):
        response = client.post("/admin/login/", form, format="multipart")
    assert response.status_code == 429


def test_refresh_rotates_the_token(user):
    first = sign_in(user)
    second = refresh(first["refresh"])
    assert second.status_code == 200
    assert bearer(second.json()["access"]).get(ME).status_code == 200
    assert refresh(first["refresh"]).status_code == 401
    # A quick repeat, such as from a second tab, does not sign the user out.
    assert refresh(second.json()["refresh"]).status_code == 200


def test_reusing_an_old_token_signs_out_everyone(user):
    first = sign_in(user)
    second = refresh(first["refresh"]).json()
    BlacklistedToken.objects.update(blacklisted_at=timezone.now() - timedelta(minutes=5))
    assert refresh(first["refresh"]).status_code == 401
    assert refresh(second["refresh"]).status_code == 401


def test_refresh_rejects_other_input(user):
    pair = sign_in(user)
    header, payload, _ = pair["refresh"].split(".")
    forged = f"{header}.{payload}.{'A' * 43}"
    for bad in ("nonsense", pair["access"], forged):
        assert refresh(bad).status_code == 401


def test_refresh_after_the_account_is_deleted(user):
    pair = sign_in(user)
    user.delete()
    assert refresh(pair["refresh"]).status_code == 401


def test_usable_tokens_are_not_stored(user):
    refresh(sign_in(user)["refresh"])
    assert set(OutstandingToken.objects.values_list("token", flat=True)) == {""}


@pytest.mark.django_db(transaction=True)
def test_a_token_used_twice_at_once_works_only_once():
    token = sign_in(UserFactory.create())["refresh"]

    def attempt(_):
        try:
            return refresh(token).status_code
        finally:
            connection.close()

    with ThreadPoolExecutor(5) as pool:
        assert sorted(pool.map(attempt, range(5))) == [200, 401, 401, 401, 401]


def test_logout_revokes_one_device(client, user):
    phone, laptop = sign_in(user), sign_in(user)
    for _ in range(2):  # signing out twice is not an error
        body = {"refresh": phone["refresh"]}
        assert client.post("/api/v1/auth/logout/", body).status_code == 204
    assert refresh(phone["refresh"]).status_code == 401
    assert refresh(laptop["refresh"]).status_code == 200


def test_logout_all(user):
    phone, laptop = sign_in(user), sign_in(user)
    other = sign_in(UserFactory.create())
    assert bearer(phone["access"]).post("/api/v1/auth/logout-all/").status_code == 204
    assert refresh(laptop["refresh"]).status_code == 401
    assert refresh(other["refresh"]).status_code == 200


def test_change_password(user, mailoutbox):
    this, other = sign_in(user), sign_in(user)
    url, new = "/api/v1/auth/password/change/", "a-brand-new-password"
    client = bearer(this["access"])

    wrong = client.post(url, {"current_password": "wrong", "new_password": new})
    assert wrong.json()["errors"][0]["field"] == "current_password"
    assert client.post(url, {"new_password": new}).status_code == 400

    response = client.post(url, {"current_password": PASSWORD, "new_password": new})
    assert response.status_code == 200
    # Existing tokens stop at once, access tokens included.
    assert bearer(other["access"]).get(ME).status_code == 401
    assert refresh(other["refresh"]).status_code == 401
    assert bearer(response.json()["access"]).get(ME).status_code == 200
    assert mailoutbox[-1].subject == "Your password was changed"


def test_refresh_notices_a_password_changed_elsewhere(user):
    pair = sign_in(user)
    user.set_password("changed-in-the-admin")
    user.save()
    assert refresh(pair["refresh"]).status_code == 401


def test_profile(client_for, user):
    client = client_for(user)
    body = {"full_name": "New Name", "email": "other@example.com", "is_staff": True}
    data = client.patch(ME, body).json()
    assert data["full_name"] == "New Name"
    assert data["email"] == user.email
    assert data["is_staff"] is False
    assert data["has_password"] is True
    assert client.put(ME, body).status_code == 405


def test_delete_account(user):
    ArticleFactory.create(author=user)
    client = bearer(sign_in(user)["access"])
    url = "/api/v1/users/me/delete/"
    assert client.post(url, {}).status_code == 400
    assert client.post(url, {"current_password": PASSWORD}).status_code == 204
    assert not User.objects.exists()
    assert client.get(ME).status_code == 401


def test_revoking_ignores_tokens_already_revoked(user):
    sign_in(user)
    tokens.revoke_all(user)
    tokens.revoke_all(user)
    assert BlacklistedToken.objects.count() == 1
