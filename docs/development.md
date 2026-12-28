# Development

## Daily commands

With `docker compose up` running:

```bash
docker compose exec app pytest -n auto                    # tests
docker compose exec app python manage.py makemigrations   # after changing models
docker compose exec app python manage.py migrate
docker compose exec app python manage.py shell
docker compose exec app python manage.py seed_demo       # sample data and an administrator
```

Code reloads when you save. After changing dependencies, run `docker compose up --build`.

### If a port is already in use

This happens when PostgreSQL or Redis is also installed on your computer. Choose other ports in a file named `.env`:

```ini
APP_PORT=8001
DB_PORT=5433
REDIS_PORT=6380
MAIL_PORT=8026
```

If you run the app outside Docker, also point it at the new ports:

```ini
DATABASE_URL=postgres://app:app@localhost:5433/app
REDIS_URL=redis://localhost:6380/0
```

### Monitoring

```bash
docker compose -f compose.yaml -f docker/monitoring/compose.yaml up --build
```

Grafana is at <http://localhost:3001> and Prometheus at <http://localhost:9090>. Change the ports with `GRAFANA_PORT` and `PROMETHEUS_PORT`.

### Without Docker for the app

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python 3.14 if you do not have it. Keep PostgreSQL and Redis in Docker:

```bash
docker compose up -d db redis
uv sync --all-extras
uv run python manage.py migrate
uv run python manage.py runserver
uv run python manage.py db_worker        # second terminal: sends the emails
```

Emails are printed in the worker's terminal.

### Before you commit

```bash
uv run ruff format . && uv run ruff check --fix .
uv run mypy
uv run pytest -n auto --cov
```

`uv run pre-commit install` runs formatting and linting on every commit.

## Adding an app

`apps/articles` shows every convention. For an app called `orders`:

1. Copy `apps/articles` to `apps/orders`. Delete its migration, and rename the classes.
2. In `apps/orders/apps.py`, set `name = "apps.orders"`.
3. Add `"apps.orders"` to `INSTALLED_APPS` in `config/settings/base.py`.
4. Add `path("orders/", include("apps.orders.api.urls"))` to `config/urls.py`.
5. Run `makemigrations`, then copy and adapt `tests/articles`.

### Where code goes

| File | Contents |
|---|---|
| `models.py` | Fields, database constraints, and querysets for common filters |
| `services.py` | Anything that changes several things, needs a transaction, or sends something |
| `tasks.py` | Background work. Pass ids, not objects |
| `api/serializers.py` | Input validation and output format |
| `api/views.py` | HTTP only: check permissions, call a service, return the result |

### Rules worth keeping

- **Inherit from `BaseModel`** for a UUIDv7 key and timestamps.
- **Filter by owner in `get_queryset`.** Other people's private data then gives 404, not 403.
- **Put rules in database constraints** when the data must never break them.
- **Fetch related objects up front** with `select_related`, and test the number of queries.
- **Endpoints are private by default.** Public ones must say `AllowAny`.
- **Raise DRF exceptions** for expected failures. They become the standard error format.
- **Log ids, not personal data.**

## Removing the example app

1. Delete `apps/articles` and `tests/articles`.
2. Remove `apps.articles` from `INSTALLED_APPS` and its line from `config/urls.py`.
3. Remove `ArticleFactory` from `tests/factories.py`, and the lines that use it in `tests/core/test_schema.py` and `tests/accounts/test_sessions.py`.
4. Remove `"articles/article/"` from `tests/accounts/test_models_and_admin.py`.

If you have already migrated, run `python manage.py migrate articles zero` before step 1.

## Background tasks

```python
from django.db import transaction
from django.tasks import task


@task
def send_receipt(order_id: str) -> None: ...


with transaction.atomic():
    order = Order.objects.create(...)
    send_receipt.enqueue(str(order.pk))
```

Tasks are rows in PostgreSQL, so the task exists only if the transaction commits. A failed task is not repeated by itself: `apps/accounts/tasks.py` shows how to retry. A worker that is killed can leave a task unfinished, so write tasks that are safe to run again.

## Tests

Tests run against PostgreSQL, because constraints and locks behave differently elsewhere. Warnings are errors, so deprecations show up early.

- `client` is an anonymous API client. `client_for(user)` is one that is signed in.
- `tests/factories.py` creates test data.
- `docker/test/smoke.py` tests the running production stack. The commands are in `docker/test/test.env`.
- Background tasks run immediately, and `mailoutbox` holds the emails.
