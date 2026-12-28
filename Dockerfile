# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.15-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app

# --- Dependencies: rebuilt only when the lock file changes ----------------------
FROM base AS dependencies
COPY --from=uv /uv /bin/uv
# The environment lives outside /app, so mounting your code does not hide it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --all-extras

# --- Development: used by compose.yaml ------------------------------------------
FROM dependencies AS development
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --all-extras
COPY . .
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# --- Production: no build tools, no development packages, not root --------------
FROM base AS production
ENV DJANGO_SETTINGS_MODULE=config.settings.production \
    PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && install -d -o app /app/media
COPY --from=dependencies /opt/venv /opt/venv
COPY . .
# Collecting files needs settings to load. These values exist only during this step.
RUN DJANGO_SECRET_KEY=used-only-while-building-the-image-to-collect-static-files \
    DJANGO_ALLOWED_HOSTS=build \
    FRONTEND_URL=https://build \
    DATABASE_URL=postgres://build/build \
    REDIS_URL=redis://build \
    python manage.py collectstatic --noinput
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s \
    CMD ["python", "-c", "import urllib.request as r; r.urlopen('http://127.0.0.1:8000/health/live/', timeout=4)"]
CMD ["gunicorn", "--config", "docker/gunicorn.conf.py", "config.wsgi"]
