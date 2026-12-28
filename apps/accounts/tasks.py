"""Background email.

Tasks take an id and create the link when they run, so no usable link is ever stored in
the task table. The messages never contain names or other text supplied by the user:
anyone can register somebody else's address, and would be able to send them spam.
"""

from datetime import timedelta
from uuid import UUID

import structlog
from django.conf import settings
from django.tasks import task
from django.utils import timezone

from apps.core.email import send_templated_email

from .links import build_link, email_verification_tokens, password_reset_tokens
from .models import User

logger = structlog.get_logger(__name__)

RETRY_DELAYS = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=30))


@task
def send_account_email(kind: str, user_id: str, attempt: int = 0) -> None:
    """Send one of the account emails, retrying while the mail server is unavailable."""
    user = User.objects.filter(pk=UUID(user_id), is_active=True).first()
    if user is None:
        return  # deleted or deactivated since the task was queued

    context: dict[str, object] = {"expires_minutes": settings.PASSWORD_RESET_TIMEOUT // 60}
    if kind == "verify_email":
        context["url"] = build_link("verify-email", user, email_verification_tokens)
    elif kind == "reset_password":
        context["url"] = build_link("reset-password", user, password_reset_tokens)

    try:
        send_templated_email(kind, user.email, context)
    except OSError:  # includes every smtplib error
        if attempt >= len(RETRY_DELAYS):
            raise
        logger.warning("email_retry", kind=kind, user_id=user_id, attempt=attempt, exc_info=True)
        later = send_account_email.using(run_after=timezone.now() + RETRY_DELAYS[attempt])
        later.enqueue(kind, user_id, attempt + 1)
