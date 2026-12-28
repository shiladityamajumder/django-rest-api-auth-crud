import importlib
import json
import logging
from datetime import timedelta

import pytest
import structlog
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.db import OperationalError
from django.http import Http404
from django.test import RequestFactory
from django.utils import timezone
from django_tasks_db.models import DBTaskResult
from rest_framework.throttling import SimpleRateThrottle

from apps.accounts.tasks import send_account_email
from apps.core.exceptions import PROBLEM_JSON
from apps.core.logging import build_logging
from apps.core.metrics import TaskQueueCollector
from apps.core.network import client_ip, show_debug_toolbar

REGISTER = "/api/v1/auth/register/"


# --- Health checks and metrics ------------------------------------------------
@pytest.mark.django_db
def test_probes_work_with_any_host(client, settings):
    settings.SECURE_SSL_REDIRECT = True
    for path in ("/health/live/", "/health/ready/", "/metrics"):
        assert client.get(path, headers={"host": "10.1.2.3"}).status_code == 200
    assert client.get("/admin/login/", headers={"host": "10.1.2.3"}).status_code != 200


@pytest.mark.django_db
def test_readiness_reports_a_broken_dependency_without_details(client, monkeypatch):
    def broken(*args, **kwargs):
        raise ConnectionError("redis://secret-host")

    monkeypatch.setattr(type(cache._connections["default"]), "set", broken)
    response = client.get("/health/ready/")
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "ok", "cache": "failed"}
    assert b"secret" not in response.content
    assert client.get("/health/live/").status_code == 200


@pytest.mark.django_db
def test_metrics_show_how_long_tasks_wait(client, settings):
    settings.TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend"}}
    now = timezone.now()
    send_account_email.enqueue("verify_email", "1")
    send_account_email.using(run_after=now + timedelta(hours=1)).enqueue("verify_email", "2")
    DBTaskResult.objects.update(enqueued_at=now - timedelta(minutes=10))
    lines = client.get("/metrics").content.decode().splitlines()
    values = dict(line.split() for line in lines if line.startswith("background_tasks"))
    assert float(values["background_tasks_waiting"]) == 1  # the scheduled one is not due
    assert 600 <= float(values["background_tasks_oldest_waiting_seconds"]) < 660


@pytest.mark.django_db
def test_metrics_survive_a_database_failure(client, monkeypatch):
    def broken(self):
        raise OperationalError

    monkeypatch.setattr(TaskQueueCollector, "collect", broken)
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"django_http_requests" in response.content


# --- Errors -------------------------------------------------------------------
def test_validation_problem(client):
    response = client.post(REGISTER, {"email": "nope"}, headers={"X-Request-ID": "abc-1"})
    body = response.json()
    assert response["Content-Type"] == PROBLEM_JSON
    assert (body["status"], body["code"], body["request_id"]) == (400, "validation_error", "abc-1")
    assert {(e["field"], e["code"]) for e in body["errors"]} == {
        ("email", "invalid"),
        ("password", "required"),
    }


def test_malformed_and_unsupported_bodies(client):
    broken = client.post(REGISTER, "{", content_type="application/json")
    assert (broken.status_code, broken.json()["code"]) == (400, "parse_error")
    form = client.post(REGISTER, "a=b", content_type="application/x-www-form-urlencoded")
    assert (form.status_code, form.json()["code"]) == (415, "unsupported_media_type")


def test_unknown_paths(client):
    response = client.get("/api/v1/nope/")
    assert (response.status_code, response.json()["code"]) == (404, "not_found")
    assert client.get("/nope/")["Content-Type"].startswith("text/html")


def test_bugs_do_not_leak_details(client, monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("apps.accounts.services.register", broken)
    body = {"email": "a@example.com", "password": "correct-horse-battery"}
    response = client.post(REGISTER, body)
    assert (response.status_code, response.json()["code"]) == (500, "server_error")
    assert b"secret" not in response.content


def test_error_pages_match_the_client(rf):
    from apps.core import views

    for view, status in (
        (views.bad_request, 400),
        (views.permission_denied, 403),
        (views.not_found, 404),
        (views.server_error, 500),
    ):
        args = () if view is views.server_error else (Http404("x"),)
        api, page = view(rf.get("/api/x"), *args), view(rf.get("/x"), *args)
        assert api.status_code == page.status_code == status
        assert api["Content-Type"] == PROBLEM_JSON
        assert page["Content-Type"].startswith("text/html")


# --- Requests -----------------------------------------------------------------
@pytest.mark.parametrize(
    ("sent", "kept"), [("abc-1", True), ("bad id{}", False), ("x" * 65, False)]
)
def test_request_id(client, sent, kept):
    returned = client.get("/api/v1/nope/", headers={"X-Request-ID": sent})["X-Request-ID"]
    assert (returned == sent) is kept
    assert returned


@pytest.mark.parametrize(
    ("proxies", "forwarded", "expected"),
    [
        (0, "1.1.1.1", "9.9.9.9"),  # nobody to trust
        (1, "6.6.6.6, 1.1.1.1", "1.1.1.1"),  # the first entry is forged
        (2, "6.6.6.6, 1.1.1.1, 2.2.2.2", "1.1.1.1"),
        (2, "1.1.1.1", "1.1.1.1"),
        (1, "", "9.9.9.9"),
    ],
)
def test_client_ip(settings, proxies, forwarded, expected):
    settings.TRUSTED_PROXY_COUNT = proxies
    request = RequestFactory().get("/", REMOTE_ADDR="9.9.9.9", HTTP_X_FORWARDED_FOR=forwarded)
    assert client_ip(request) == expected


def test_security_headers(client):
    response = client.get("/admin/login/")
    assert "default-src 'self'" in response["Content-Security-Policy"]
    assert "unsafe-inline" not in response["Content-Security-Policy"]
    assert response["X-Frame-Options"] == "DENY"
    assert response["X-Content-Type-Options"] == "nosniff"


@pytest.mark.django_db
def test_access_log_names_the_user_but_not_the_query(client_for, client, user, monkeypatch):
    lines = []
    monkeypatch.setattr(
        "apps.core.middleware.logger.info", lambda event, **fields: lines.append(fields)
    )
    client_for(user).get("/api/v1/users/me/?email=private")
    client.get("/api/v1/articles/")
    assert [line["user_id"] for line in lines] == [str(user.pk), None]
    assert lines[0]["path"] == "/api/v1/users/me/"


# --- Throttling ---------------------------------------------------------------
@pytest.mark.django_db
def test_messages_to_one_address_are_limited(client, monkeypatch, mailoutbox):
    rates = {**SimpleRateThrottle.THROTTLE_RATES, "email": "2/hour"}
    monkeypatch.setattr(SimpleRateThrottle, "THROTTLE_RATES", rates)
    statuses = [
        client.post(
            "/api/v1/auth/password/forgot/", {"email": email}, REMOTE_ADDR=f"10.0.0.{n}"
        ).status_code
        for n, email in enumerate(
            ["a@example.com", "A@example.com", "a@example.com", "b@example.com"]
        )
    ]
    assert statuses == [202, 202, 429, 202]


@pytest.mark.django_db
@pytest.mark.parametrize("email", ["a@" + "b" * 300 + ".com", r"\ud800@example.com"])
def test_unusable_addresses_do_not_break_the_limit(client, email):
    body = f'{{"email": "{email}"}}'
    response = client.post("/api/v1/auth/password/forgot/", body, content_type="application/json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_sign_in_attempts_are_limited_per_client(client, monkeypatch):
    rates = {**SimpleRateThrottle.THROTTLE_RATES, "auth": "2/min"}
    monkeypatch.setattr(SimpleRateThrottle, "THROTTLE_RATES", rates)
    for n in range(3):
        body = {"email": f"{n}@example.com", "password": "x"}
        response = client.post("/api/v1/auth/login/", body)
    assert (response.status_code, response.json()["code"]) == (429, "throttled")
    assert "Retry-After" in response


# --- Project ------------------------------------------------------------------
@pytest.mark.django_db
def test_no_missing_migrations():
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)


@pytest.mark.django_db
def test_cleanup(capsys, settings):
    settings.TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend"}}
    call_command("cleanup")
    assert "Cleanup finished" in capsys.readouterr().out


def test_api_docs(client):
    schema = client.get("/api/schema/", headers={"accept": "application/json"})
    assert schema.status_code == 200
    page = client.get("/api/docs/")
    assert b"cdn." not in page.content  # everything is served from this site


def test_debug_toolbar_follows_debug(rf, settings):
    settings.DEBUG = False
    assert show_debug_toolbar(rf.get("/")) is False


def test_json_logs_include_the_request_id_and_traceback(capsys):
    config = build_logging(level="INFO", json=True)
    logger = logging.getLogger("test.json")
    handler = logging.StreamHandler()
    formatter = dict(config["formatters"]["structured"])
    handler.setFormatter(formatter.pop("()")(**formatter))
    logger.addHandler(handler)
    logger.propagate = False
    try:
        with structlog.contextvars.bound_contextvars(request_id="r1"):
            try:
                raise ValueError("boom")
            except ValueError:
                logger.exception("failed %s", "badly", extra={"order_id": 7})
    finally:
        logger.removeHandler(handler)
        structlog.reset_defaults()
        build_logging(level="WARNING", json=False)
    line = json.loads(capsys.readouterr().err)
    assert line["event"] == "failed badly"
    assert (line["request_id"], line["order_id"], line["level"]) == ("r1", 7, "error")
    assert line["exception"][0]["exc_value"] == "boom"
    # Local variables can hold passwords and must stay out of the logs.
    assert not line["exception"][0]["frames"][0].get("locals")


# --- Production settings ------------------------------------------------------
PRODUCTION = {
    "DJANGO_SECRET_KEY": "k" * 60,
    "DJANGO_ALLOWED_HOSTS": "api.example.com",
    "FRONTEND_URL": "https://app.example.com",
    "DATABASE_URL": "postgres://u:p@db/app",
    "REDIS_URL": "redis://redis/0",
}


def load_production(monkeypatch, **changes):
    for name, value in {**PRODUCTION, **changes}.items():
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    import config.settings.base

    importlib.reload(config.settings.base)
    import config.settings.production

    return importlib.reload(config.settings.production)


@pytest.fixture
def _restore_settings_modules():
    yield
    import config.settings.base

    importlib.reload(config.settings.base)
    build_logging(level="WARNING", json=False)


@pytest.mark.usefixtures("_restore_settings_modules")
def test_production_settings(monkeypatch):
    module = load_production(monkeypatch, S3_BUCKET="files")
    assert module.DEBUG is False
    assert module.API_DOCS_ENABLED is False
    assert module.SECURE_SSL_REDIRECT is True
    assert module.CSRF_TRUSTED_ORIGINS == ["https://api.example.com"]
    assert module.STORAGES["default"]["OPTIONS"]["bucket_name"] == "files"


@pytest.mark.usefixtures("_restore_settings_modules")
@pytest.mark.parametrize(
    "changes",
    [
        {"DJANGO_SECRET_KEY": "short"},
        {"DJANGO_ALLOWED_HOSTS": "*"},
        {"FRONTEND_URL": "http://app.example.com"},
        {"DATABASE_URL": None},
        {"REDIS_URL": None},
    ],
    ids=lambda changes: next(iter(changes)),
)
def test_production_refuses_unsafe_settings(monkeypatch, changes):
    load_production(monkeypatch)
    with pytest.raises(ImproperlyConfigured):
        load_production(monkeypatch, **changes)
