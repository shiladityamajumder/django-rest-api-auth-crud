"""Authentication and account endpoints."""

from typing import Any, cast

from django.conf import settings
from django.contrib.auth import authenticate
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle
from rest_framework.views import APIView

from apps.accounts import services, tokens
from apps.accounts.models import User
from apps.core.throttling import EmailAddressThrottle

from .serializers import (
    ChangePasswordSerializer,
    CurrentPasswordSerializer,
    EmailSerializer,
    GoogleLoginSerializer,
    LinkSerializer,
    LoginSerializer,
    MessageSerializer,
    RefreshSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    TokenPairSerializer,
    UserSerializer,
)

CHECK_INBOX = "Check your inbox. If the address can be used, a message is on its way."


class AccountView(APIView):
    """Base for endpoints that take one serializer and call one service."""

    throttle_scope = "auth"
    serializer_class: type[serializers.Serializer[Any]]

    def validated(self, request: Request) -> dict[str, Any]:
        serializer = self.serializer_class(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return cast("dict[str, Any]", serializer.validated_data)


class PublicView(AccountView):
    permission_classes = (AllowAny,)
    # Ignore any Authorization header: an expired token must not block signing in again.
    authentication_classes = ()

    def get_authenticate_header(self, request: Request) -> str:
        return "Bearer"  # keeps failures 401 rather than 403


class EmailSendingView(PublicView):
    def get_throttles(self) -> list[BaseThrottle]:
        return [*super().get_throttles(), EmailAddressThrottle()]


class RegisterView(EmailSendingView):
    serializer_class = RegisterSerializer

    @extend_schema(
        summary="Create an account",
        description="Sends a verification email. The response is the same if the address is taken.",
        request=RegisterSerializer,
        responses={202: MessageSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        services.register(**self.validated(request))
        return Response({"detail": CHECK_INBOX}, status=status.HTTP_202_ACCEPTED)


class ResendVerificationView(EmailSendingView):
    serializer_class = EmailSerializer

    @extend_schema(
        summary="Send the verification email again",
        request=EmailSerializer,
        responses={202: MessageSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        services.resend_verification(**self.validated(request))
        return Response({"detail": CHECK_INBOX}, status=status.HTTP_202_ACCEPTED)


class VerifyEmailView(PublicView):
    serializer_class = LinkSerializer

    @extend_schema(
        summary="Confirm an email address", request=LinkSerializer, responses={204: None}, auth=[]
    )
    def post(self, request: Request) -> Response:
        services.verify_email(**self.validated(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class LoginView(PublicView):
    serializer_class = LoginSerializer

    @extend_schema(
        summary="Sign in", request=LoginSerializer, responses={200: TokenPairSerializer}, auth=[]
    )
    def post(self, request: Request) -> Response:
        data = self.validated(request)
        # django-axes marks Django's request, not DRF's wrapper, when it locks an account.
        user = authenticate(request._request, username=data["email"], password=data["password"])
        if user is None:
            raise AuthenticationFailed("Incorrect email or password.", "invalid_credentials")
        # Only someone who knows the password learns that the address is unverified.
        if not user.is_email_verified:
            raise PermissionDenied("Verify your email address first.", "email_not_verified")
        return Response(services.sign_in(request._request, user))


class GoogleLoginView(PublicView):
    serializer_class = GoogleLoginSerializer

    @extend_schema(
        summary="Sign in with Google",
        description="Returns 404 unless `GOOGLE_OAUTH_CLIENT_ID` is configured.",
        request=GoogleLoginSerializer,
        responses={200: TokenPairSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        if not settings.GOOGLE_OAUTH_CLIENT_ID:
            raise Http404
        return Response(services.sign_in_with_google(request._request, **self.validated(request)))


class RefreshView(PublicView):
    serializer_class = RefreshSerializer

    @extend_schema(
        summary="Exchange a refresh token",
        description="Returns a new pair. The old refresh token stops working.",
        request=RefreshSerializer,
        responses={200: TokenPairSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        return Response(tokens.rotate_tokens(self.validated(request)["refresh"]))


class LogoutView(PublicView):
    serializer_class = RefreshSerializer

    @extend_schema(
        summary="Sign out this device", request=RefreshSerializer, responses={204: None}, auth=[]
    )
    def post(self, request: Request) -> Response:
        tokens.revoke(self.validated(request)["refresh"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class LogoutAllView(APIView):
    @extend_schema(summary="Sign out every device", request=None, responses={204: None})
    def post(self, request: Request) -> Response:
        tokens.revoke_all(cast("User", request.user))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ForgotPasswordView(EmailSendingView):
    serializer_class = EmailSerializer

    @extend_schema(
        summary="Request a password reset",
        request=EmailSerializer,
        responses={202: MessageSerializer},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        services.request_password_reset(**self.validated(request))
        return Response({"detail": CHECK_INBOX}, status=status.HTTP_202_ACCEPTED)


class ResetPasswordView(PublicView):
    serializer_class = ResetPasswordSerializer

    @extend_schema(
        summary="Set a new password from an emailed link",
        request=ResetPasswordSerializer,
        responses={204: None},
        auth=[],
    )
    def post(self, request: Request) -> Response:
        services.reset_password(**self.validated(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordView(AccountView):
    serializer_class = ChangePasswordSerializer

    @extend_schema(
        summary="Change your password",
        description="Signs out every device and returns new tokens for this one.",
        request=ChangePasswordSerializer,
        responses={200: TokenPairSerializer},
    )
    def post(self, request: Request) -> Response:
        new_password = self.validated(request)["new_password"]
        pair = services.change_password(cast("User", request.user), new_password=new_password)
        return Response(pair)


class MeView(generics.RetrieveUpdateAPIView[User]):
    """Your own account."""

    serializer_class = UserSerializer
    http_method_names = ("get", "patch", "head", "options")

    def get_object(self) -> User:
        return cast("User", self.request.user)


class DeleteAccountView(AccountView):
    serializer_class = CurrentPasswordSerializer

    @extend_schema(
        summary="Delete your account and everything in it",
        request=CurrentPasswordSerializer,
        responses={204: None},
    )
    def post(self, request: Request) -> Response:
        self.validated(request)
        services.delete_account(cast("User", request.user))
        return Response(status=status.HTTP_204_NO_CONTENT)
