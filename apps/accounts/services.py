"""Account use cases. Views stay thin and call these; so can commands and tasks.

Responses never reveal whether an address has an account: registration and password
reset look the same either way, and the answer arrives by email.
"""

import structlog
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.signals import user_logged_in
from django.db import IntegrityError, transaction
from django.http import HttpRequest
from django.utils import timezone
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import status
from rest_framework.exceptions import APIException, AuthenticationFailed

from apps.core.exceptions import Conflict

from .links import email_verification_tokens, password_reset_tokens, user_id_from
from .models import User
from .tasks import send_account_email
from .tokens import TokenPair, issue_tokens, revoke_all

logger = structlog.get_logger(__name__)


class InvalidLink(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This link is invalid or has expired. Request a new one."
    default_code = "invalid_link"


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Google sign-in is unavailable. Try again later."
    default_code = "service_unavailable"


def register(*, email: str, password: str, full_name: str = "") -> None:
    """Create an unverified account, or email the owner if the address is taken."""
    email = User.objects.normalize_email(email)
    try:
        with transaction.atomic():
            user = User.objects.create_user(email, password, full_name=full_name)
            _send("verify_email", user)
        logger.info("user_registered", user_id=str(user.pk))
    except IntegrityError:
        # Taken, possibly by a request that ran at the same moment. Both paths hash the
        # password once, so the response time does not reveal which one was taken.
        _register_again(email, password, full_name)


@transaction.atomic
def _register_again(email: str, password: str, full_name: str) -> None:
    user = User.objects.select_for_update().filter(email=email).first()
    if user is None or not user.is_active:
        return
    if user.is_email_verified:
        _send("account_exists", user)
        return
    # Nobody has proved they own this address yet, so the latest attempt wins and earlier
    # links stop working. Otherwise a stranger could register your address first and keep
    # their password after you confirm the email.
    user.password = make_password(password)
    user.full_name = full_name
    user.save(update_fields=["password", "full_name", "updated_at"])
    _send("verify_email", user)


def resend_verification(*, email: str) -> None:
    user = User.objects.filter(
        email=User.objects.normalize_email(email), is_active=True, email_verified_at=None
    ).first()
    if user:
        _send("verify_email", user)


@transaction.atomic
def verify_email(*, uid: str, token: str) -> None:
    user = _user_from_link(uid)
    if not email_verification_tokens.check_token(user, token):
        raise InvalidLink
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at", "updated_at"])


def sign_in(request: HttpRequest, user: User) -> TokenPair:
    """Issue tokens for a user whose identity has been established."""
    # Updates last_login and clears failed attempts.
    user_logged_in.send(sender=User, request=request, user=user)
    return issue_tokens(user)


def request_password_reset(*, email: str) -> None:
    # Accounts without a password are included: this is how Google users can add one.
    user = User.objects.filter(email=User.objects.normalize_email(email), is_active=True).first()
    if user:
        _send("reset_password", user)


@transaction.atomic
def reset_password(*, uid: str, token: str, new_password: str) -> None:
    user = _user_from_link(uid)
    if not password_reset_tokens.check_token(user, token):
        raise InvalidLink
    # Opening the link proves control of the address.
    user.email_verified_at = user.email_verified_at or timezone.now()
    _set_password(user, new_password)


@transaction.atomic
def change_password(user: User, *, new_password: str) -> TokenPair:
    """Change the password, sign out every device, and keep this one signed in."""
    _set_password(user, new_password)
    return issue_tokens(user)


def delete_account(user: User) -> None:
    """Delete the account and everything that belongs to it."""
    user_id = str(user.pk)
    user.delete()
    logger.info("user_deleted", user_id=user_id)


def sign_in_with_google(request: HttpRequest, *, credential: str) -> TokenPair:
    """Sign in with an ID token from Google, creating the account on first use."""
    try:
        claims = google_id_token.verify_oauth2_token(  # type: ignore[no-untyped-call]
            credential, google_requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
        )
    except TransportError as exc:  # Google's public keys could not be downloaded
        raise ServiceUnavailable from exc
    except (ValueError, GoogleAuthError) as exc:
        raise AuthenticationFailed("The Google credential is not valid.") from exc
    if not claims.get("email") or not claims.get("email_verified"):
        raise AuthenticationFailed("Your Google account has no verified email address.")
    try:
        user = _google_user(claims)
    except IntegrityError as exc:  # two first-time sign-ins at once
        raise Conflict("Please try again.") from exc
    return sign_in(request, user)


@transaction.atomic
def _google_user(claims: dict[str, str]) -> User:
    email = User.objects.normalize_email(claims["email"])
    user = User.objects.filter(google_id=claims["sub"]).first()
    if user is None:
        user = User.objects.select_for_update().filter(email=email).first()
        if user is None:
            return User.objects.create_user(
                email,
                full_name=claims.get("name", "")[:150],
                google_id=claims["sub"],
                email_verified_at=timezone.now(),
            )
        # Google only vouches for addresses it hosts. For others, the person who verified
        # the address with Google may no longer own it, so do not join the accounts.
        hosted_by_google = email.endswith("@gmail.com") or bool(claims.get("hd"))
        if not hosted_by_google or user.google_id:
            raise Conflict("An account with this email exists. Sign in with your password.")
        if user.is_active:
            if not user.is_email_verified:
                # Whoever chose this password never proved they own the address.
                user.set_unusable_password()
                user.email_verified_at = timezone.now()
            user.google_id = claims["sub"]
            user.save()
    if not user.is_active:
        raise AuthenticationFailed("This account is not active.")
    return user


def _user_from_link(uid: str) -> User:
    user_id = user_id_from(uid)
    if user_id is None:
        raise InvalidLink
    # The lock stops one link from being used twice at the same moment.
    user = User.objects.select_for_update().filter(pk=user_id, is_active=True).first()
    if user is None:
        raise InvalidLink
    return user


def _set_password(user: User, new_password: str) -> None:
    user.set_password(new_password)
    user.save(update_fields=["password", "email_verified_at", "updated_at"])
    revoke_all(user)
    _send("password_changed", user)


def _send(kind: str, user: User) -> None:
    send_account_email.enqueue(kind, str(user.pk))
