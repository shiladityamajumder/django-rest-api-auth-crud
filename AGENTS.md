# Instructions for coding agents

Django 6.1, Python 3.14, PostgreSQL 18. Read `docs/development.md` for conventions and `docs/architecture.md` for the reasons.

## Commands

```bash
uv run ruff format . && uv run ruff check --fix .
uv run mypy
uv run pytest -n auto --cov      # needs PostgreSQL: docker compose up -d db
```

All three must pass before a change is finished.

## Rules

- Views handle HTTP, `services.py` holds behaviour, and models hold constraints and querysets.
- Copy the structure of `apps/articles` for new resources.
- Endpoints are private unless they say `AllowAny`. Filter private data in `get_queryset`.
- Pass ids to background tasks, and enqueue them inside the transaction that needs them.
- Never log personal data, tokens or request bodies.
- Every fix gets a test that fails without it.
- Do not edit applied migrations or weaken a test to make it pass.
