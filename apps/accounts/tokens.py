"""Issuing, rotating and revoking JWTs.

This replaces Simple JWT's own refresh logic, which lets one refresh token be used twice
at the same moment, does not notice password changes, and fails for deleted accounts.
"""

import contextlib
from datetime import timedelta
from typing import TypedDict

import structlog
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from .models import User

logger = structlog.get_logger(__name__)

# Two browser tabs can refresh together, or a response can get lost on the way. Reuse this
# soon after rotation is refused, but not treated as theft.
REUSE_GRACE = timedelta(seconds=30)


class TokenPair(TypedDict):
    access: str
    refresh: str


class _RotatingToken(RefreshToken):
    """Checks signature, type and expiry; `rotate_tokens` checks the blacklist itself."""

    def check_blacklist(self) -> None:
        pass


def issue_tokens(user: User) -> TokenPair:
    refresh = RefreshToken.for_user(user)
    # Simple JWT keeps a usable copy in the database. Only the id is needed to revoke it.
    OutstandingToken.objects.filter(jti=refresh["jti"]).update(token="")
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def rotate_tokens(raw: str) -> TokenPair:
    """Exchange a refresh token for a new pair. Each refresh token works once."""
    try:
        token = _RotatingToken(raw)  # type: ignore[arg-type]
    except TokenError as exc:
        raise InvalidToken from exc

    with transaction.atomic():
        # Locking the user makes simultaneous refreshes run one after the other.
        user = (
            User.objects.select_for_update()
            .filter(pk=token.get(api_settings.USER_ID_CLAIM), is_active=True)
            .first()
        )
        if user is None:
            raise InvalidToken
        if token.get(api_settings.REVOKE_TOKEN_CLAIM) != get_md5_hash_password(user.password):
            raise InvalidToken  # the password changed since this token was issued
        used = BlacklistedToken.objects.filter(token__jti=token["jti"]).first()
        if used is None:
            token.blacklist()
            return issue_tokens(user)

    if timezone.now() - used.blacklisted_at > REUSE_GRACE:
        # A token from the past means someone copied it. We cannot tell the owner from the
        # thief, so both have to sign in again.
        logger.warning("refresh_token_reused", user_id=str(user.pk))
        revoke_all(user)
    raise InvalidToken


def revoke(raw: str) -> None:
    """Sign out one device. A token that no longer works needs no further action."""
    with contextlib.suppress(TokenError):
        RefreshToken(raw).blacklist()  # type: ignore[arg-type]


def revoke_all(user: User) -> None:
    """Sign out everywhere. Access tokens already issued last until they expire."""
    active = OutstandingToken.objects.filter(
        user=user, expires_at__gt=timezone.now(), blacklistedtoken=None
    )
    BlacklistedToken.objects.bulk_create(
        [BlacklistedToken(token=token) for token in active], ignore_conflicts=True
    )
