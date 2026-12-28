"""Example resource showing the project's conventions. Copy it, then delete it."""

from typing import ClassVar, Self

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.db import models
from django.db.models import Q

from apps.accounts.models import User
from apps.core.models import BaseModel


class ArticleQuerySet(models.QuerySet["Article"]):
    def visible_to(self, user: User | AnonymousUser) -> Self:
        """Published articles, plus the user's own drafts."""
        published = Q(status=Article.Status.PUBLISHED)
        return self.filter(published | Q(author=user) if user.is_authenticated else published)


class Article(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="articles"
    )
    title = models.CharField(max_length=200)
    body = models.TextField(max_length=50_000)
    status = models.CharField(max_length=20, choices=Status, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)

    objects: ClassVar = ArticleQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = (models.Index(fields=("status", "-published_at"), name="article_published_idx"),)
        constraints = (
            # Rules the data must always follow belong in the database, where no code path
            # can skip them.
            models.CheckConstraint(
                condition=Q(status="draft", published_at=None)
                | Q(status="published", published_at__isnull=False),
                name="article_published_at_matches_status",
            ),
        )

    def __str__(self) -> str:
        return self.title
