"""Gunicorn settings for the production image."""

import os
import shutil

from prometheus_client import multiprocess

from apps.core.logging import build_logging

bind = "0.0.0.0:8000"
# Requests handled at once = workers x threads. Each thread may use one database
# connection, so keep DB_POOL_MAX_SIZE at or above the number of threads.
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))

timeout = 30
graceful_timeout = 25  # finish running requests before a deploy stops the container
keepalive = 65  # longer than most proxies keep idle connections, so they close first
# Replace workers now and then, at different times, to contain memory leaks.
max_requests = 20_000
max_requests_jitter = 4_000
control_socket_disable = True  # it needs a writable home directory
worker_tmp_dir = "/dev/shm"  # noqa: S108 - heartbeat files must not wait for a disk

# The app writes its own access log. Send Gunicorn's messages through the same format.
accesslog = None
logconfig_dict = build_logging(level="INFO", json=True)
logconfig_dict["loggers"]["gunicorn.error"] = {"level": "INFO", "handlers": [], "propagate": True}


def on_starting(server):
    """Start with empty metrics. Workers share them through files in this directory."""
    if directory := os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        shutil.rmtree(directory, ignore_errors=True)
        os.makedirs(directory)


def child_exit(server, worker):
    if "PROMETHEUS_MULTIPROC_DIR" in os.environ:
        multiprocess.mark_process_dead(worker.pid)
