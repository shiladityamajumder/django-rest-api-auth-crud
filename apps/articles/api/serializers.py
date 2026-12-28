from rest_framework import serializers

from apps.accounts.models import User
from apps.articles.models import Article


class AuthorSerializer(serializers.ModelSerializer[User]):
    """What the public may see of an author. Never include the email address here."""

    class Meta:
        model = User
        fields = ("id", "full_name")
        read_only_fields = fields


class ArticleSerializer(serializers.ModelSerializer[Article]):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Article
        fields = (
            "id",
            "author",
            "title",
            "body",
            "status",
            "published_at",
            "created_at",
            "updated_at",
        )
        # Status changes through the publish and unpublish actions.
        read_only_fields = ("id", "status", "published_at", "created_at", "updated_at")
