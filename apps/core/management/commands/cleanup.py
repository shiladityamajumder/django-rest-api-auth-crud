from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Delete expired sessions, tokens, login attempts and finished tasks. Run it daily."

    def handle(self, *args: Any, **options: Any) -> None:
        call_command("clearsessions")
        call_command("flushexpiredtokens")
        call_command("axes_reset_logs", age=30)
        call_command("prune_db_task_results")
        self.stdout.write("Cleanup finished")
