# Configuration

Settings come from environment variables, or from `.env` in the project folder. Real environment variables win.

| Settings module | Used by |
|---|---|
| `config.settings.local` | `manage.py`, and `compose.yaml` |
| `config.settings.test` | pytest |
| `config.settings.production` | The production image |

## Required in production

The app does not start without these.

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | At least 50 random characters. Changing it signs everyone out. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names. `compose.prod.yaml` sets it from `DOMAIN`. |
| `FRONTEND_URL` | Where links in emails point. Must be HTTPS. |
| `DATABASE_URL` | `postgres://user:password@host:5432/name`. Set by `compose.prod.yaml`. |
| `REDIS_URL` | `redis://host:6379/0`. Set by `compose.prod.yaml`. |

`compose.prod.yaml` also needs `DOMAIN` and `POSTGRES_PASSWORD`.

## General

| Variable | Default | Description |
|---|---|---|
| `PROJECT_NAME` | `Django Boilerplate` | Shown in emails and the API docs. |
| `DJANGO_ADMIN_URL` | `admin/` | Path of the admin site. |
| `API_DOCS_ENABLED` | off in production | Serve the schema and Swagger UI. |
| `CORS_ALLOWED_ORIGINS` | none | Comma-separated origins of browser clients on other domains. |
| `CSRF_TRUSTED_ORIGINS` | your allowed hosts | Origins allowed to submit forms, such as the admin. |
| `TRUSTED_PROXY_COUNT` | `0` | Number of proxies you run in front of the app. |

**Get `TRUSTED_PROXY_COUNT` right.** Too low, and all users share one rate limit. Too high, and clients can fake their address. Caddy alone is 1; a load balancer in front of Caddy makes it 2.

## Sign-in

| Variable | Default | Description |
|---|---|---|
| `JWT_ACCESS_MINUTES` | `10` | Lifetime of access tokens. |
| `JWT_REFRESH_DAYS` | `14` | Lifetime of refresh tokens. |
| `JWT_SIGNING_KEY` | the secret key | A separate key for tokens. |
| `GOOGLE_OAUTH_CLIENT_ID` | none | Turns on Google sign-in. |
| `THROTTLE_ANON`, `THROTTLE_USER` | `60/min`, `300/min` | Requests per client. |
| `THROTTLE_AUTH` | `20/min` | Sign-in and account requests per client. |
| `THROTTLE_EMAIL` | `5/hour` | Messages to one address. |

## Email

| Variable | Default |
|---|---|
| `SMTP_HOST`, `SMTP_PORT` | `localhost`, `587` |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | none |
| `SMTP_USE_TLS` | `true` |
| `DEFAULT_FROM_EMAIL` | `no-reply@example.com` |

## Database

| Variable | Default | Description |
|---|---|---|
| `DB_POOL_MIN_SIZE`, `DB_POOL_MAX_SIZE` | `1`, `8` | Connections per process. |
| `DB_STATEMENT_TIMEOUT_MS` | `15000` | Longest query. `0` means no limit. |

## Server

| Variable | Default | Description |
|---|---|---|
| `WEB_CONCURRENCY` | `2` | Gunicorn processes. |
| `GUNICORN_THREADS` | `4` | Threads per process. Keep `DB_POOL_MAX_SIZE` at least this high. |
| `SECURE_HSTS_SECONDS` | `3600` | How long browsers insist on HTTPS. |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD` | `false` | Extend that to subdomains and browser preload lists. |

## Logs and errors

| Variable | Default | Description |
|---|---|---|
| `LOG_LEVEL` | `INFO` | |
| `SENTRY_DSN` | none | Turns on Sentry. |
| `SENTRY_ENVIRONMENT` | `production` | |
| `SENTRY_TRACES_SAMPLE_RATE` | `0` | Share of requests to trace, from 0 to 1. |
| `RELEASE` | none | Version shown in Sentry, such as the commit. |

## Uploaded files

Files go to `media/` unless a bucket is set. Any S3-compatible service works. Nothing in the template accepts uploads yet, and the app does not serve `media/`.

| Variable | Description |
|---|---|
| `S3_BUCKET` | Turns on S3 storage. |
| `S3_REGION`, `S3_ENDPOINT_URL` | The endpoint is needed only for services other than AWS. |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Not needed on AWS with an attached role. |
