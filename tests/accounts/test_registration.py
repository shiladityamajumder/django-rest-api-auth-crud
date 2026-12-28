import re
from smtplib import SMTPServerDisconnected
from urllib.parse import parse_qs, urlsplit

import pytest
from django.db import transaction
from django.tasks import task_backends
from django_tasks_db.models import DBTaskResult

from apps.accounts import services
from apps.accounts.models import User
from apps.accounts.tasks import RETRY_DELAYS, send_account_email
from tests.factories import PASSWORD, UserFactory

pytestmark = pytest.mark.django_db

REGISTER = "/api/v1/auth/register/"
VERIFY = "/api/v1/auth/email/verify/"
RESEND = "/api/v1/auth/email/resend/"
LOGIN = "/api/v1/auth/login/"
FORGOT = "/api/v1/auth/password/forgot/"
RESET = "/api/v1/auth/password/reset/"


def link_from(message):
    url = re.search(r"https://\S+", message.body).group()
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


def register(client, email="new@example.com", password=PASSWORD, **extra):
    return client.post(REGISTER, {"email": email, "password": password, **extra})


def login(client, email, password=PASSWORD):
    return client.post(LOGIN, {"email": email, "password": password})


def test_register_verify_and_sign_in(client, mailoutbox):
    assert register(client, "New@Example.com", full_name="New Person").status_code == 202
    assert mailoutbox[0].to == ["new@example.com"]
    assert mailoutbox[0].subject == "Confirm your email address"

    before = login(client, "new@example.com")
    assert (before.status_code, before.json()["code"]) == (403, "email_not_verified")

    link = link_from(mailoutbox[0])
    assert client.post(VERIFY, link).status_code == 204
    assert set(login(client, "NEW@example.com").json()) == {"access", "refresh"}
    # The link works once.
    assert client.post(VERIFY, link).json()["code"] == "invalid_link"


def test_a_new_account_has_no_special_rights(client):
    """The first version of this project let anyone register as an administrator."""
    register(client, is_staff=True, is_superuser=True, email_verified_at="2026-01-01T00:00:00Z")
    user = User.objects.get()
    assert not user.is_staff
    assert not user.is_superuser
    assert not user.is_email_verified


def test_registering_a_taken_address_looks_the_same(client, mailoutbox):
    owner = UserFactory.create(email="owner@example.com")
    fresh = register(client, "someone@example.com")
    taken = register(client, "Owner@example.com", password="another-long-password")

    assert (taken.status_code, taken.json()) == (fresh.status_code, fresh.json())
    assert mailoutbox[-1].to == ["owner@example.com"]
    assert mailoutbox[-1].subject == "You already have an account"
    owner.refresh_from_db()
    assert owner.check_password(PASSWORD)


def test_a_stranger_cannot_register_your_address_and_keep_access(client, mailoutbox):
    register(client, "victim@example.com", password="attackers-password")
    register(client, "victim@example.com", password=PASSWORD)

    assert client.post(VERIFY, link_from(mailoutbox[0])).status_code == 400  # superseded
    assert client.post(VERIFY, link_from(mailoutbox[1])).status_code == 204
    assert login(client, "victim@example.com", "attackers-password").status_code == 401
    assert login(client, "victim@example.com").status_code == 200


def test_emails_contain_no_text_supplied_by_the_user(client, mailoutbox):
    """Otherwise anyone could send spam from your domain by registering other people."""
    register(client, full_name="Visit evil.example")
    message = mailoutbox[0]
    assert "evil" not in message.body + message.alternatives[0].content + message.subject


@pytest.mark.parametrize(
    ("password", "code"),
    [
        ("short", "password_too_short"),
        ("password1234", "password_too_common"),
        ("91827364554", "password_entirely_numeric"),
        ("new@example.com", "password_too_similar"),
        ("x" * 129, "max_length"),
    ],
)
def test_weak_passwords_are_rejected(client, password, code):
    response = register(client, password=password)
    assert response.status_code == 400
    assert {(e["field"], e["code"]) for e in response.json()["errors"]} == {("password", code)}


def test_resend_only_reaches_unverified_accounts(client, mailoutbox):
    UserFactory.create(email="done@example.com")
    UserFactory.create(email="waiting@example.com", email_verified_at=None)
    responses = [
        client.post(RESEND, {"email": f"{name}@example.com"})
        for name in ("done", "waiting", "unknown")
    ]
    assert len({(r.status_code, r.content) for r in responses}) == 1
    assert [m.to for m in mailoutbox] == [["waiting@example.com"]]


def test_password_reset(client, mailoutbox):
    user = UserFactory.create(email_verified_at=None)
    assert client.post(FORGOT, {"email": user.email.upper()}).status_code == 202
    body = {**link_from(mailoutbox[0]), "new_password": "a-brand-new-password"}

    assert client.post(RESET, {**body, "new_password": "short"}).status_code == 400
    assert client.post(RESET, body).status_code == 204
    assert client.post(RESET, body).json()["code"] == "invalid_link"
    # The link also proved that the address belongs to the user.
    assert login(client, user.email, "a-brand-new-password").status_code == 200
    assert mailoutbox[-1].subject == "Your password was changed"


def test_password_reset_does_not_reveal_accounts(client, mailoutbox):
    UserFactory.create(email="inactive@example.com", is_active=False)
    known = UserFactory.create()
    responses = [
        client.post(FORGOT, {"email": email})
        for email in (known.email, "inactive@example.com", "unknown@example.com")
    ]
    assert len({(r.status_code, r.content) for r in responses}) == 1
    assert len(mailoutbox) == 1


def test_links_are_not_interchangeable_and_reject_garbage(client, mailoutbox):
    user = UserFactory.create(email_verified_at=None)
    client.post(RESEND, {"email": user.email})
    link = link_from(mailoutbox[0])
    assert client.post(RESET, {**link, "new_password": "a-brand-new-password"}).status_code == 400
    for uid in ("x", "AAAA", "é", link["uid"][:-3]):
        assert client.post(VERIFY, {**link, "uid": uid}).json()["code"] == "invalid_link"


def test_links_expire(client, mailoutbox, settings):
    user = UserFactory.create()
    client.post(FORGOT, {"email": user.email})
    settings.PASSWORD_RESET_TIMEOUT = -1
    body = {**link_from(mailoutbox[0]), "new_password": "a-brand-new-password"}
    assert client.post(RESET, body).json()["code"] == "invalid_link"


def test_email_is_retried_then_given_up(user, monkeypatch, settings):
    settings.TASKS = {"default": {"BACKEND": "django.tasks.backends.dummy.DummyBackend"}}

    def fail(*args):
        raise SMTPServerDisconnected

    monkeypatch.setattr("apps.accounts.tasks.send_templated_email", fail)
    send_account_email.call("reset_password", str(user.pk))
    (retry,) = task_backends["default"].results
    assert retry.args == ["reset_password", str(user.pk), 1]
    assert retry.task.run_after is not None
    with pytest.raises(SMTPServerDisconnected):
        send_account_email.call("reset_password", str(user.pk), len(RETRY_DELAYS))


def test_email_to_a_deleted_user_is_skipped(user, mailoutbox):
    user.delete()
    send_account_email.call(
        "reset_password", str(user.pk or "0198f000-0000-7000-8000-000000000000")
    )
    assert mailoutbox == []


def test_the_email_is_queued_only_if_the_account_is_saved(settings):
    settings.TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend"}}

    @transaction.atomic
    def register_then_fail():
        services.register(email="a@example.com", password=PASSWORD)
        raise RuntimeError

    with pytest.raises(RuntimeError):
        register_then_fail()
    assert (User.objects.count(), DBTaskResult.objects.count()) == (0, 0)

    services.register(email="a@example.com", password=PASSWORD)
    assert (User.objects.count(), DBTaskResult.objects.count()) == (1, 1)
