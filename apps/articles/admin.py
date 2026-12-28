from django.contrib import admin

from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin[Article]):
    list_display = ("title", "author", "status", "published_at")
    list_filter = ("status",)
    list_select_related = ("author",)
    search_fields = ("title", "author__email")
    autocomplete_fields = ("author",)
    readonly_fields = ("created_at", "updated_at")
