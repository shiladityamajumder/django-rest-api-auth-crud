"""Sending templated email."""

from typing import Any

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def send_templated_email(template: str, to: str, context: dict[str, Any]) -> None:
    """Send `emails/<template>.{subject.txt,txt,html}`. Call it from a background task."""
    context = {"project_name": settings.PROJECT_NAME, **context}
    subject = render_to_string(f"emails/{template}.subject.txt", context)
    message = EmailMultiAlternatives(
        subject=" ".join(subject.split()),  # a line break in a subject is an error
        body=render_to_string(f"emails/{template}.txt", context),
        to=[to],
    )
    message.attach_alternative(render_to_string(f"emails/{template}.html", context), "text/html")
    message.send()
