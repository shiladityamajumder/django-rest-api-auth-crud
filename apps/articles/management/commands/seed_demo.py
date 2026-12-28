from datetime import timedelta
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.articles.models import Article

EMAIL = "demo@example.com"
PASSWORD = "demo-password"  # noqa: S105 - published in the README, and refused outside DEBUG

ARTICLES = (
    ("Why every endpoint is private by default", True),
    ("Storing tasks and data in one transaction", True),
    ("What makes a refresh token safe to rotate", True),
    ("UUIDv7 keys: ordered, but not guessable", True),
    ("Letting the database enforce the rules", True),
    ("One error format for the whole API", True),
    ("Notes for the next article", False),
)


class Command(BaseCommand):
    help = "Create an administrator and sample articles for trying things out. Development only."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEBUG:
            raise CommandError("This creates an administrator with a public password.")
        user = User.objects.filter(email=EMAIL).first()
        if user is None:
            user = User.objects.create_superuser(EMAIL, PASSWORD, full_name="Demo User")
        for number, (title, published) in enumerate(ARTICLES):
            state: dict[str, Any] = {}
            if published:
                date = timezone.now() - timedelta(days=number)
                state = {"status": Article.Status.PUBLISHED, "published_at": date}
            Article.objects.get_or_create(
                author=user, title=title, defaults={"body": f"{title}. Sample text.", **state}
            )
        self.stdout.write(f"Sign in with {EMAIL} and {PASSWORD}")
