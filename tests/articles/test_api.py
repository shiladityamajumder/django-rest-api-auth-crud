import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError

from apps.articles.models import Article
from tests.factories import ArticleFactory, UserFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/articles/"


def url(article, action=""):
    return f"{URL}{article.pk}/{action}"


def titles(response):
    assert response.status_code == 200, response.json()
    return [item["title"] for item in response.json()["results"]]


def test_create(client, client_for, user):
    body = {"title": "Hello", "body": "World", "status": "published"}
    assert client.post(URL, body).status_code == 401

    response = client_for(user).post(URL, body)
    assert response.status_code == 201
    data = response.json()
    assert data["author"] == {"id": str(user.pk), "full_name": user.full_name}
    assert data["status"] == "draft"  # only the publish action can change this


def test_drafts_are_visible_only_to_their_author(client, client_for, user):
    ArticleFactory.create(title="Public", published=True)
    draft = ArticleFactory.create(title="Draft", author=user)
    stranger = client_for(UserFactory.create())

    assert titles(client.get(URL)) == ["Public"]
    assert titles(stranger.get(URL)) == ["Public"]
    assert titles(client_for(user).get(URL)) == ["Draft", "Public"]
    assert client.get(url(draft)).status_code == 404
    assert stranger.patch(url(draft), {"title": "x"}).status_code == 404
    assert client_for(user).get(url(draft)).status_code == 200


def test_only_the_author_can_change_a_published_article(client, client_for, user):
    article = ArticleFactory.create(author=user, published=True)
    stranger = client_for(UserFactory.create())
    for target in (stranger, client):
        expected = 403 if target is stranger else 401
        assert target.patch(url(article), {"title": "x"}).status_code == expected
        assert target.delete(url(article)).status_code == expected
        assert target.post(url(article, "unpublish/")).status_code == expected

    assert client_for(user).patch(url(article), {"title": "New"}).json()["title"] == "New"
    assert client_for(user).delete(url(article)).status_code == 204


def test_publish_and_unpublish(client_for, user):
    article = ArticleFactory.create(author=user)
    client = client_for(user)
    first = client.post(url(article, "publish/")).json()
    assert first["status"] == "published"
    # Publishing again keeps the original date.
    assert client.post(url(article, "publish/")).json()["published_at"] == first["published_at"]
    draft = client.post(url(article, "unpublish/")).json()
    assert (draft["status"], draft["published_at"]) == ("draft", None)


def test_database_keeps_status_and_date_consistent():
    article = ArticleFactory.create()
    with pytest.raises(IntegrityError):
        Article.objects.filter(pk=article.pk).update(status="published")


def test_filter_search_and_order(client):
    old, new = (
        ArticleFactory.create(title=title, published=True) for title in ("Apple pie", "Zebra")
    )
    assert titles(client.get(URL, {"author": str(old.author_id)})) == ["Apple pie"]
    assert titles(client.get(URL, {"search": "zeb"})) == ["Zebra"]
    assert titles(client.get(URL, {"ordering": "title"})) == ["Apple pie", "Zebra"]
    after = {"published_after": new.published_at.isoformat()}
    assert titles(client.get(URL, after)) == ["Zebra"]
    assert client.get(URL, {"author": "not-a-uuid"}).status_code == 400
    assert client.get(URL, {"status": "nonsense"}).status_code == 400


def test_pagination(client):
    ArticleFactory.create_batch(3, published=True)
    page = client.get(URL, {"page_size": 2}).json()
    assert page["count"] == 3
    assert len(page["results"]) == 2
    assert client.get(page["next"]).json()["next"] is None
    assert client.get(URL, {"page": 99}).status_code == 404


def test_list_uses_a_fixed_number_of_queries(client, django_assert_num_queries):
    ArticleFactory.create_batch(10, published=True)
    with django_assert_num_queries(2):  # count and page
        client.get(URL)


def test_strange_input_is_a_client_error(client, client_for, user):
    assert client.get(f"{URL}not-a-uuid/").status_code == 404
    signed_in = client_for(user)
    for body in ({"title": "a\x00b", "body": "x"}, {"title": "x" * 201, "body": "x"}, []):
        assert signed_in.post(URL, body, format="json").status_code == 400


def test_date_filters_accept_any_offset(client):
    def status(date):
        return client.get(URL, {"published_after": date}).status_code

    assert status("2026-01-01T06:00:00+22:19") == 200  # PostgreSQL allows less than 16 hours
    assert status("0001-01-01T00:00:00+05:00") == 400  # before year 1 in UTC
    assert status("yesterday") == 400


def test_seed_demo(client, settings):
    with pytest.raises(CommandError):
        call_command("seed_demo")
    settings.DEBUG = True
    for _ in range(2):  # running it again changes nothing
        call_command("seed_demo", verbosity=0)
    assert client.get(URL).json()["count"] == 6
    body = {"email": "demo@example.com", "password": "demo-password"}
    assert client.post("/api/v1/auth/login/", body).status_code == 200
