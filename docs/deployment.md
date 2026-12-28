# Deployment

## One server

`compose.prod.yaml` runs everything on one machine: Caddy, the app, a worker, a daily cleanup job, PostgreSQL and Redis.

1. Point your domain's DNS at the server, and open ports 80 and 443.
2. Copy `.env.example` to `.env` and fill in the required values.
3. Start it:

   ```bash
   docker compose -f compose.prod.yaml up --build -d
   docker compose -f compose.prod.yaml exec app python manage.py createsuperuser
   ```

Caddy gets a certificate on first start. To deploy a new version, pull the code and run the first command again. Migrations run before the new version starts, and requests fail for a few seconds while containers are replaced.

### Before real users arrive

- [ ] Set up backups, and restore one to prove that it works.
- [ ] Send yourself a password reset, to test email.
- [ ] Set `SENTRY_DSN`, or collect the logs somewhere.
- [ ] Watch `/health/ready/` and the metrics below.
- [ ] After a week without HTTPS problems, set `SECURE_HSTS_SECONDS=31536000`.

## Other platforms

The image runs on any container platform. Run it with these commands:

| Process | Command | Copies |
|---|---|---|
| Web | the image's default | any number |
| Worker | `python manage.py db_worker` | any number |
| Migrations | `python manage.py migrate` | once per release, before the web process |
| Cleanup | `python manage.py cleanup` | once a day |

Set `DB_STATEMENT_TIMEOUT_MS=0` for the last two. The proxy in front must replace `X-Forwarded-Proto` and append to `X-Forwarded-For`. It must also keep `/health/` and `/metrics` private.

## Backups

```bash
docker compose -f compose.prod.yaml exec -T db pg_dump -U app -Fc app > backup.dump
```

To restore into an empty database:

```bash
docker compose -f compose.prod.yaml exec -T db pg_restore -U app -d app --clean --if-exists < backup.dump
```

Keep copies on another machine. A managed database that can restore to any moment is better for important data. Redis holds nothing that needs a backup.

## Monitoring

| Path on port 8000 | Purpose |
|---|---|
| `/health/live/` | The process responds. Restart it if this fails. |
| `/health/ready/` | The database and cache respond. Stop sending traffic if this fails. |
| `/metrics` | Prometheus metrics for requests, responses and latency. |

Caddy does not publish these paths. Besides request rates and response times, `/metrics` shows how many background tasks are due and how long the oldest has waited.

To run Prometheus and Grafana on the same server:

```bash
docker compose -f compose.prod.yaml -f docker/monitoring/compose.yaml up --build -d
```

Grafana needs no login, so it listens on the server itself only. Open <http://localhost:3001> through an SSH tunnel: `ssh -L 3001:localhost:3001 your-server`.

[alerts.yml](../docker/monitoring/alerts.yml) defines four alerts: the app is down, more than 2% of requests fail, responses are slow, and tasks are not processed. To be notified, connect Prometheus to [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/). Failed tasks are listed in the admin site.

## Load testing

This starts the production stack on your own computer with throwaway data, then measures it for about a minute:

```bash
docker compose --env-file docker/test/test.env up --build -d
docker compose --env-file docker/test/test.env run --rm k6
docker compose --env-file docker/test/test.env down -v
```

Results with the default 2 workers and 16 simultaneous clients, on a desktop PC (Intel i3-10105) that also ran the database and the load generator:

| Request | Per second | Median | 95% faster than |
|---|---|---|---|
| Create an article | 178 | 72 ms | 179 ms |
| List 20 articles | 150 | 101 ms | 147 ms |
| Search articles | 145 | 108 ms | 155 ms |
| Sign in | 18 | 911 ms | 1246 ms |

No request failed. Signing in is slow on purpose: hashing the password takes most of the time, which is what makes stolen hashes expensive to guess.

## Scaling

1. Raise `WEB_CONCURRENCY` to about the number of CPU cores.
2. Move PostgreSQL to its own machine or a managed service.
3. Run more web and worker containers.

PostgreSQL needs room for `processes × DB_POOL_MAX_SIZE` connections, plus one or more for each worker. The default limit is 100. Beyond that, put PgBouncer in between.

## Safe migrations

Old code still runs while a migration is applied. Make changes in steps that work with both versions: add a nullable column, deploy code that fills it, then make it required. Remove a column only after no running code uses it.
