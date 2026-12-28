from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.articles import services
from apps.articles.models import Article

from .filters import ArticleFilter
from .permissions import IsAuthorOrReadOnly
from .serializers import ArticleSerializer


@extend_schema_view(
    list=extend_schema(summary="List published articles and your own drafts"),
    create=extend_schema(summary="Write an article, saved as a draft"),
    retrieve=extend_schema(summary="Read an article"),
    update=extend_schema(summary="Replace an article"),
    partial_update=extend_schema(summary="Change parts of an article"),
    destroy=extend_schema(summary="Delete an article"),
)
class ArticleViewSet(viewsets.ModelViewSet[Article]):
    """Articles. Everyone sees published ones; drafts are visible only to their author."""

    queryset = Article.objects.none()  # lets the schema generator find the model
    serializer_class = ArticleSerializer
    permission_classes = (IsAuthorOrReadOnly,)
    filterset_class = ArticleFilter
    search_fields = ("title", "body")
    ordering_fields = ("created_at", "published_at", "title")

    def get_queryset(self) -> QuerySet[Article]:
        # Other people's drafts are filtered out here, so they give 404 rather than 403
        # and nobody can find out that they exist.
        return Article.objects.visible_to(self.request.user).select_related("author")

    def perform_create(self, serializer: BaseSerializer[Article]) -> None:
        serializer.save(author=self.request.user)

    @extend_schema(summary="Publish an article", request=None, responses=ArticleSerializer)
    @action(detail=True, methods=["post"])
    def publish(self, request: Request, pk: str) -> Response:
        article = services.publish(self.get_object())
        return Response(self.get_serializer(article).data)

    @extend_schema(summary="Turn it back into a draft", request=None, responses=ArticleSerializer)
    @action(detail=True, methods=["post"])
    def unpublish(self, request: Request, pk: str) -> Response:
        article = services.unpublish(self.get_object())
        return Response(self.get_serializer(article).data)
