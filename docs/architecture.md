# Architecture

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

A request passes through a view, which checks permissions and validates input. The view calls a service, which changes data in a transaction and may enqueue a task. Views know about HTTP and services do not, so commands and tasks can use the same services.

## Decisions

### Background tasks live in PostgreSQL

Django 6 has its own task API. The `django-tasks-db` backend stores tasks in the same database as your data, so a task and the change that caused it are saved together or not at all. With a separate broker, either can be lost.

The cost is throughput and features: expect hundreds of tasks per second, not tens of thousands, and no built-in retries. The package is young, too. Task code uses only Django's API, so you can move to another backend by changing the `TASKS` setting.

### JWT access tokens, refresh tokens checked in the database

Access tokens last 10 minutes and are verified without looking up the session. Refresh tokens last 14 days, work once, and can be revoked.

Simple JWT's own refresh endpoint has gaps: one token can be used twice at the same moment, password changes are ignored, and a deleted account causes a server error. `apps/accounts/tokens.py` replaces it. If an old refresh token is used again after 30 seconds, it was probably stolen, so every session of that user ends.

```mermaid
sequenceDiagram
    participant Owner
    participant API
    participant Thief
    Owner->>API: refresh with token 1
    API-->>Owner: token 2 (token 1 is now used)
    Note over Thief: more than 30 seconds later
    Thief->>API: refresh with stolen token 1
    API-->>Thief: 401, and every session ends
    Owner->>API: refresh with token 2
    API-->>Owner: 401, sign in again
```

If your only client is a website on the same domain, Django's session cookies are simpler and safer. Keep refresh tokens out of `localStorage`, where any script on the page can read them.

### UUIDv7 primary keys

They do not reveal how many records exist and cannot be guessed. Unlike random UUIDs, they are ordered by time, so inserts stay fast. They do reveal when a record was created.

### Lowercase email as the login name

The database enforces that addresses are lowercase and unique, so `A@x.com` and `a@x.com` cannot become two accounts.

### Few packages

Content Security Policy, tasks and connection pooling come from Django itself. Each remaining package does something that is easy to get wrong by hand.

## Security

| Risk | Protection |
|---|---|
| Password guessing | Lockout for 15 minutes after 5 failures for one account from one address, in the API and the admin. Rate limit of 20 sign-in requests a minute per client. |
| Finding out who has an account | Registration, password reset and sign-in answer the same way whether or not the account exists. |
| Registering someone else's address | The account is unusable until the owner confirms it, and only the latest password survives. |
| Joining accounts through Google | Only when Google hosts the address, or the account was created with Google. |
| Stolen refresh token | Single use, with reuse detection. The database stores no usable tokens. |
| Stolen access token | Expires in 10 minutes and stops working when the password changes. Changing the password or deleting the account needs the current password. |
| Forged client addresses | `X-Forwarded-For` is read only as far as the proxies you run. |
| Email flooding | 5 messages an hour to one address. Messages contain no text supplied by users. |
| Script injection in the admin | Strict Content Security Policy without `unsafe-inline`. |
| Secrets in logs | No request bodies, query strings, or local variables in tracebacks. |

### Known limits

- An attacker with many addresses gets 5 attempts for one account from each. Two-factor authentication is the real answer and is not included.
- "Sign out everywhere" ends refresh tokens at once, but access tokens last until they expire.
- Rate limits need Redis. If it is down, requests that use them fail and `/health/ready/` reports it.
- Changing an email address is not included.
