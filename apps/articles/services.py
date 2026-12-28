"""State changes that involve more than saving a field."""

import structlog
from django.db import transaction
from django.utils import timezone

from .models import Article

logger = structlog.get_logger(__name__)


@transaction.atomic
def publish(article: Article) -> Article:
    """Publish an article. Publishing it again changes nothing."""
    article = (
        Article.objects.select_for_update(of=("self",)).select_related("author").get(pk=article.pk)
    )
    if article.status != Article.Status.PUBLISHED:
        article.status = Article.Status.PUBLISHED
        article.published_at = timezone.now()
        article.save(update_fields=["status", "published_at", "updated_at"])
        logger.info("article_published", article_id=str(article.pk))
    return article


@transaction.atomic
def unpublish(article: Article) -> Article:
    article = (
        Article.objects.select_for_update(of=("self",)).select_related("author").get(pk=article.pk)
    )
    article.status = Article.Status.DRAFT
    article.published_at = None
    article.save(update_fields=["status", "published_at", "updated_at"])
    return article
