# Django REST API Boilerplate

[![CI](https://github.com/shiladityamajumder/django-rest-api-auth-crud/actions/workflows/ci.yml/badge.svg)](https://github.com/shiladityamajumder/django-rest-api-auth-crud/actions/workflows/ci.yml)
![Python 3.14](https://img.shields.io/badge/python-3.14-3776AB?logo=python&logoColor=white)
![Django 6.1](https://img.shields.io/badge/django-6.1-0C4B33?logo=django)
![PostgreSQL 18](https://img.shields.io/badge/postgresql-18-4169E1?logo=postgresql&logoColor=white)
![Types: mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A production-ready starting point for REST APIs: accounts and sign-in, background tasks, monitoring and deployment. Every push builds the full production stack and signs up a user through HTTPS and email.

![Grafana dashboard with request rate, server errors, response times and the task queue](docs/images/dashboard.png)

## Try it

You need [Docker](https://docs.docker.com/get-started/get-docker/). There is nothing to configure.

```bash
git clone https://github.com/shiladityamajumder/django-rest-api-auth-crud.git
cd django-rest-api-auth-crud
docker compose up --build -d
docker compose exec app python manage.py seed_demo
```

The last command creates sample articles and an administrator: `demo@example.com`, password `demo-password`.

| Address | What is there |
|---|---|
| <http://localhost:8000/api/docs/> | Interactive API documentation |
| <http://localhost:8000/admin/> | Admin site |
| <http://localhost:8025> | Every email the app sends |

To see the dashboard above at <http://localhost:3001>, [add the monitoring stack](docs/development.md#monitoring). If a port is already in use, [choose another one](docs/development.md#if-a-port-is-already-in-use).

## Problems this project solves

Most of the work in an API like this is in the cases a tutorial skips. Each one below links to the code and to the test that proves it.

| Problem | Solution | Code | Test |
|---|---|---|---|
| A stolen refresh token keeps working | Tokens work once. Using an old one again ends every session of that user | [tokens.py](apps/accounts/tokens.py) | [test_sessions.py](tests/accounts/test_sessions.py) |
| Two simultaneous refreshes both succeed | A row lock lets exactly one through | [tokens.py](apps/accounts/tokens.py) | [test_sessions.py](tests/accounts/test_sessions.py) |
| Someone registers with your email address before you do | Their password stops working when you register | [services.py](apps/accounts/services.py) | [test_registration.py](tests/accounts/test_registration.py) |
| An email is lost, or sent for a change that was rolled back | Tasks are saved in the same transaction as the data | [tasks.py](apps/accounts/tasks.py) | [test_registration.py](tests/accounts/test_registration.py) |
| The task worker stops and nobody notices | Its queue is measured, and an alert fires | [metrics.py](apps/core/metrics.py) | [test_core.py](tests/core/test_core.py) |
| Clients fake their IP address to avoid rate limits | Only your own proxies are trusted | [network.py](apps/core/network.py) | [test_core.py](tests/core/test_core.py) |
| Unexpected input causes a server error | Every endpoint is tested with generated input | [schema.py](apps/core/schema.py) | [test_schema.py](tests/core/test_schema.py) |

[Architecture](docs/architecture.md) explains these decisions, what they cost, and the known limits.

## What is included

**Accounts:** registration with email verification, password reset and change, Google sign-in, profile, account deletion, sign-out for one device or all, and lockout after repeated failures.

**API:** permissions, filters, search and pagination, shown in one example resource. Errors follow [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457), and the OpenAPI documentation is generated from the code.

**Operations:** background tasks without a message broker, JSON logs with request IDs, Prometheus metrics, a Grafana dashboard, alerts, health checks and optional Sentry.

**Deployment:** one command starts the production stack with automatic HTTPS. Containers run without root on a read-only file system, and the app refuses to start with unsafe settings.

## How it fits together

```mermaid
flowchart LR
    client([Client]) --> caddy[Caddy<br/>HTTPS]
    caddy --> app[Django<br/>Gunicorn]
    app --> pg[(PostgreSQL<br/>data and tasks)]
    app --> redis[(Redis<br/>cache, rate limits)]
    worker[Worker] --> pg
    worker --> smtp[Mail server]
    prometheus[Prometheus] -. scrapes .-> app
    grafana[Grafana] --> prometheus
```

```
apps/
├── core/          Shared code: base model, errors, logging, metrics, email
├── accounts/      Users, tokens and sign-in
└── articles/      Example resource. Copy it, then delete it
config/            Settings for each environment, and URLs
docker/            Gunicorn, Caddy, monitoring, and tests of the production stack
docs/              Guides
tests/             Mirrors apps/
```

## Quality checks

These run on every push:

- **Tests** against real PostgreSQL. CI fails below 95% coverage.
- **Generated input** for every endpoint, checked against the API's own schema.
- **A smoke test** of the production image with Caddy, the worker and a mail server.
- **Static checks:** strict types, linting, and a scan for vulnerable packages.
- **Django's deployment checks**, with warnings treated as errors.

A [load test](docs/deployment.md#load-testing) is included, with results.

## API

![Swagger UI listing the article endpoints](docs/images/api-docs.png)

<details>
<summary>All endpoints</summary>

All paths start with `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register/` | Create an account |
| POST | `/auth/email/verify/`, `/auth/email/resend/` | Confirm the email address |
| POST | `/auth/login/`, `/auth/google/` | Sign in |
| POST | `/auth/refresh/` | Get new tokens |
| POST | `/auth/logout/`, `/auth/logout-all/` | Sign out one device, or all |
| POST | `/auth/password/forgot/`, `/reset/`, `/change/` | Manage the password |
| GET, PATCH | `/users/me/` | Your profile |
| POST | `/users/me/delete/` | Delete your account |
| GET, POST | `/articles/` | List and create articles |
| GET, PUT, PATCH, DELETE | `/articles/{id}/` | Read, change and delete one |
| POST | `/articles/{id}/publish/`, `/unpublish/` | Change its status |

Links in emails open `FRONTEND_URL/verify-email` and `FRONTEND_URL/reset-password` with `uid` and `token` in the query string. Your front end sends both values to the matching endpoint.

</details>

## Use it for your project

1. Change `name` in `pyproject.toml`, and set `PROJECT_NAME` in `.env`.
2. Build your first app by following [Adding an app](docs/development.md#adding-an-app).
3. [Remove the example app](docs/development.md#removing-the-example-app).

| Guide | Contents |
|---|---|
| [Development](docs/development.md) | Daily commands, adding an app, testing |
| [Architecture](docs/architecture.md) | How the parts fit, and why they were chosen |
| [Configuration](docs/configuration.md) | Every setting |
| [Deployment](docs/deployment.md) | Going live, backups, monitoring and scaling |

## License

[MIT](LICENSE) © [Shiladitya Majumder](https://github.com/shiladityamajumder)
