from typing import ClassVar

from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class LowercaseEmailField(forms.EmailField):
    def to_python(self, value: object) -> str:
        return User.objects.normalize_email(super().to_python(value))


class CreateForm(AdminUserCreationForm[User]):
    class Meta:
        model = User
        fields = ("email",)
        field_classes: ClassVar = {"email": LowercaseEmailField}


class ChangeForm(UserChangeForm[User]):
    class Meta:
        model = User
        fields = "__all__"
        field_classes: ClassVar = {"email": LowercaseEmailField}


@admin.register(User)
class UserAdmin(DjangoUserAdmin[User]):
    form = ChangeForm
    add_form = CreateForm
    list_display = ("email", "full_name", "is_active", "is_staff", "email_verified_at")
    list_filter = ("is_active", "is_staff", "is_superuser")
    search_fields = ("email", "full_name")
    ordering = ("-created_at",)
    readonly_fields = ("last_login", "created_at", "updated_at", "google_id")
    fieldsets = (
        (None, {"fields": ("email", "password", "full_name")}),
        ("Status", {"fields": ("is_active", "email_verified_at", "google_id")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "usable_password", "password1", "password2"),
            },
        ),
    )
