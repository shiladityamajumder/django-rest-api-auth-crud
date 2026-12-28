"""Single-use links for email verification and password reset."""

from urllib.parse import urlencode
from uuid import UUID

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import User


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Tokens stop working once the address is verified or the password changes."""

    key_salt = "apps.accounts.links.EmailVerificationTokenGenerator"

    def _make_hash_value(self, user: User, timestamp: int) -> str:
        return f"{super()._make_hash_value(user, timestamp)}{user.email_verified_at}"


email_verification_tokens = EmailVerificationTokenGenerator()
password_reset_tokens = default_token_generator


def build_link(path: str, user: User, generator: PasswordResetTokenGenerator) -> str:
    query = urlencode(
        {"uid": urlsafe_base64_encode(user.pk.bytes), "token": generator.make_token(user)}
    )
    return f"{settings.FRONTEND_URL}/{path}?{query}"


def user_id_from(uid: str) -> UUID | None:
    try:
        return UUID(bytes=urlsafe_base64_decode(uid))
    except ValueError:
        return None
