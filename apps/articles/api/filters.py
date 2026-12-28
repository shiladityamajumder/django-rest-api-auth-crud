import django_filters

from apps.articles.models import Article
from apps.core.filters import UTCDateTimeFilter


class ArticleFilter(django_filters.FilterSet):
    author = django_filters.UUIDFilter(field_name="author_id")
    published_after = UTCDateTimeFilter(field_name="published_at", lookup_expr="gte")
    published_before = UTCDateTimeFilter(field_name="published_at", lookup_expr="lt")

    class Meta:
        model = Article
        fields = ("status",)
