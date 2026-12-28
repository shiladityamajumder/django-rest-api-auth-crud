"""The /metrics page: request metrics from django-prometheus, plus the task queue."""

from collections.abc import Iterator

import structlog
from django.db import connection
from django.db.models import Case, Count, F, Min, When
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from django_prometheus.exports import ExportToDjangoView
from django_tasks_db.models import DBTaskResult
from prometheus_client import CollectorRegistry, generate_latest
from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import Collector

logger = structlog.get_logger(__name__)


class TaskQueueCollector(Collector):
    """Shows whether workers keep up. Read from the database, so any web process can answer."""

    def collect(self) -> Iterator[GaugeMetricFamily]:
        now = timezone.now()
        # Tasks that are not scheduled for a certain time have a date far in the future.
        due = Case(When(run_after__lte=now, then=F("run_after")), default=F("enqueued_at"))
        queue = DBTaskResult.objects.ready().aggregate(count=Count("pk"), oldest=Min(due))
        age = (now - queue["oldest"]).total_seconds() if queue["oldest"] else 0
        yield GaugeMetricFamily(
            "background_tasks_waiting", "Tasks that are due and not started", queue["count"]
        )
        yield GaugeMetricFamily(
            "background_tasks_oldest_waiting_seconds", "How long the oldest one has waited", age
        )


def metrics(request: HttpRequest) -> HttpResponse:
    response: HttpResponse = ExportToDjangoView(request)
    registry = CollectorRegistry()
    try:
        registry.register(TaskQueueCollector())
        response.content += generate_latest(registry)
    except Exception:
        # Request metrics matter most while the database is down, so still return those.
        logger.warning("task_metrics_failed", exc_info=True)
    finally:
        release_connection()
    return response


def release_connection() -> None:
    """Return the connection to the pool. Django does this only for normal requests."""
    if not connection.in_atomic_block:
        connection.close()
