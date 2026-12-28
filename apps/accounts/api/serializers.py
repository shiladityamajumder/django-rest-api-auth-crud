from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import User

# Hashing cost grows with length, so an upper limit prevents abuse.
MAX_PASSWORD_LENGTH = 128


class PasswordField(serializers.CharField):
    def __init__(self, **kwargs: Any) -> None:
        kwargs.setdefault("max_length", MAX_PASSWORD_LENGTH)
        super().__init__(
            write_only=True, trim_whitespace=False, style={"input_type": "password"}, **kwargs
        )


def check_password_strength(field: str, password: str, user: User | None = None) -> None:
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        problems = [
            serializers.ErrorDetail(error.messages[0], error.code or "invalid")
            for error in exc.error_list
        ]
        raise serializers.ValidationError({field: problems}) from exc


class EmailSerializer(serializers.Serializer[Any]):
    email = serializers.EmailField(max_length=254)


class RegisterSerializer(EmailSerializer):
    password = PasswordField()
    full_name = serializers.CharField(max_length=150, required=False, default="", allow_blank=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # An unsaved user lets the validators reject passwords that resemble the email.
        user = User(email=attrs["email"], full_name=attrs["full_name"])
        check_password_strength("password", attrs["password"], user)
        return attrs


class LoginSerializer(EmailSerializer):
    password = PasswordField()


class GoogleLoginSerializer(serializers.Serializer[Any]):
    credential = serializers.CharField(
        max_length=4096, write_only=True, help_text="ID token from Google Identity Services."
    )


class LinkSerializer(serializers.Serializer[Any]):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)


class ResetPasswordSerializer(LinkSerializer):
    new_password = PasswordField()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        check_password_strength("new_password", attrs["new_password"])
        return attrs


class CurrentPasswordSerializer(serializers.Serializer[Any]):
    """Confirms sensitive actions, so a stolen access token is not enough."""

    current_password = PasswordField(
        required=False, help_text="Required unless the account has no password."
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user = self.context["request"].user
        if user.has_usable_password() and not user.check_password(attrs.get("current_password")):
            raise serializers.ValidationError(
                {"current_password": serializers.ErrorDetail("Incorrect password.", "incorrect")}
            )
        return attrs


class ChangePasswordSerializer(CurrentPasswordSerializer):
    new_password = PasswordField()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        attrs = super().validate(attrs)
        user = self.context["request"].user
        check_password_strength("new_password", attrs["new_password"], user)
        return attrs


class RefreshSerializer(serializers.Serializer[Any]):
    refresh = serializers.CharField(max_length=4096)


class TokenPairSerializer(serializers.Serializer[Any]):
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)


class MessageSerializer(serializers.Serializer[Any]):
    detail = serializers.CharField(read_only=True)


class UserSerializer(serializers.ModelSerializer[User]):
    has_password = serializers.BooleanField(source="has_usable_password", read_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "full_name", "is_staff", "has_password", "created_at")
        read_only_fields = ("id", "email", "is_staff", "created_at")
