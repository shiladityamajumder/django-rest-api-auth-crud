# Standard library imports
import csv

# Third-party library imports
from rangefilter.filters import DateRangeFilter

# Django imports
from django.contrib import admin
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _

# Local application imports
from .models import (
        User, PasswordResetOTP, ContactUs
    )


# Register your models here.


# ***** =====  Custom Admin Panel Code ===== *****
# ! Custom UserAdmin Admin Panel Code
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Custom admin class for the User model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'email', 'user_type', 'phone_number', 'country_code', 
        'is_active', 'is_verified', 'date_joined'
    )

    # Filters
    list_filter = (
        'user_type', 'is_active', 'is_verified', 
        ('date_joined', DateRangeFilter),  # Date range filter for date_joined
    )

    # Searchable fields
    search_fields = (
        'email', 'phone_number', 'country_code', 'user_type', 
        'first_name', 'last_name'
    )

    # Fields to display as read-only
    readonly_fields = ('date_joined',)

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('email', 'username', 'password', 'user_type')
        }),
        ('Profile Information', {
            'fields': ('first_name', 'last_name', 'profile_picture', 'bio', 'date_of_birth')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'country_code', 'address', 'city', 'state', 'country', 'postal_code')
        }),
        ('Mechanic-specific Fields', {
            'fields': (
                'mechanic_license_number', 'years_of_experience', 'specialization', 
                'is_available', 'average_rating', 'total_ratings', 'hourly_rate', 
                'service_radius', 'is_certified', 'certification_details'
            ),
            'classes': ('collapse',)  # Collapsible section
        }),
        ('Customer-specific Fields', {
            'fields': ('emergency_contact_name', 'emergency_contact_number'),
            'classes': ('collapse',)  # Collapsible section
        }),
        ('Settings', {
            'fields': ('device_token', 'is_voice_alert', 'is_push_notification', 'dark_mode')
        }),
        ('Audit Fields', {
            'fields': ('date_joined', 'referral_code')
        }),
        ('OTP Verification', {
            'fields': ('verification_code', 'expiration_time', 'is_verified')
        }),
    )

    # Custom actions
    actions = ['export_users_to_csv', 'mark_active', 'mark_inactive', 'mark_verified', 'mark_unverified']

    def export_users_to_csv(self, request, queryset):
        """Export selected User records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="users.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Email', 'User Type', 'Phone Number', 'Country Code', 
                'First Name', 'Last Name', 'Is Active', 'Is Verified', 
                'Date Joined'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.email,
                    record.user_type,
                    record.phone_number or '',
                    record.country_code or '',
                    record.first_name or '',
                    record.last_name or '',
                    record.is_active,
                    record.is_verified,
                    record.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_users_to_csv.short_description = "Export selected Users to CSV"

    def mark_active(self, request, queryset):
        """Mark selected Users as active."""
        queryset.update(is_active=True)
        self.message_user(request, "Selected Users have been marked as active.")
    mark_active.short_description = "Mark selected Users as active"

    def mark_inactive(self, request, queryset):
        """Mark selected Users as inactive."""
        queryset.update(is_active=False)
        self.message_user(request, "Selected Users have been marked as inactive.")
    mark_inactive.short_description = "Mark selected Users as inactive"

    def mark_verified(self, request, queryset):
        """Mark selected Users as verified."""
        queryset.update(is_verified=True)
        self.message_user(request, "Selected Users have been marked as verified.")
    mark_verified.short_description = "Mark selected Users as verified"

    def mark_unverified(self, request, queryset):
        """Mark selected Users as unverified."""
        queryset.update(is_verified=False)
        self.message_user(request, "Selected Users have been marked as unverified.")
    mark_unverified.short_description = "Mark selected Users as unverified"

    # Default ordering
    ordering = ['-date_joined']


# ! Custom PasswordResetOTPAdmin Admin Panel Code
@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(admin.ModelAdmin):
    """Custom admin class for the PasswordResetOTP model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'user', 'otp', 'is_valid', 'is_verified', 
        'is_expired', 'created_at', 'updated_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_valid', 'is_verified', 'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('updated_at', DateRangeFilter),  # Date range filter for updated_at
    )

    # Searchable fields
    search_fields = (
        'user__email', 'otp'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'updated_at', 'is_expired')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('user', 'otp')
        }),
        ('Status', {
            'fields': ('is_valid', 'is_verified', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'is_expired'),
        }),
    )

    # Custom actions
    actions = ['export_otps_to_csv', 'mark_valid', 'mark_invalid', 'mark_verified', 'mark_unverified']

    def export_otps_to_csv(self, request, queryset):
        """Export selected PasswordResetOTP records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="password_reset_otps.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'User Email', 'OTP', 'Is Valid', 'Is Verified', 
                'Is Expired', 'Created At', 'Updated At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.user.email if record.user else '',  # User email
                    record.otp,
                    record.is_valid,
                    record.is_verified,
                    record.is_expired(),
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_otps_to_csv.short_description = "Export selected Password Reset OTPs to CSV"

    def mark_valid(self, request, queryset):
        """Mark selected OTPs as valid."""
        queryset.update(is_valid=True)
        self.message_user(request, "Selected OTPs have been marked as valid.")
    mark_valid.short_description = "Mark selected OTPs as valid"

    def mark_invalid(self, request, queryset):
        """Mark selected OTPs as invalid."""
        queryset.update(is_valid=False)
        self.message_user(request, "Selected OTPs have been marked as invalid.")
    mark_invalid.short_description = "Mark selected OTPs as invalid"

    def mark_verified(self, request, queryset):
        """Mark selected OTPs as verified."""
        queryset.update(is_verified=True)
        self.message_user(request, "Selected OTPs have been marked as verified.")
    mark_verified.short_description = "Mark selected OTPs as verified"

    def mark_unverified(self, request, queryset):
        """Mark selected OTPs as unverified."""
        queryset.update(is_verified=False)
        self.message_user(request, "Selected OTPs have been marked as unverified.")
    mark_unverified.short_description = "Mark selected OTPs as unverified"

    # Default ordering
    ordering = ['-created_at']


# ! Custom ContactUsAdmin Admin Panel Code
@admin.register(ContactUs)
class ContactUsAdmin(admin.ModelAdmin):
    """Custom admin class for the ContactUs model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'name', 'email', 'phone_number', 'message', 
        'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'name', 'email', 'phone_number', 'message'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('name', 'email', 'phone_number', 'message')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_contact_entries_to_csv', 'mark_active', 'mark_inactive']

    def export_contact_entries_to_csv(self, request, queryset):
        """Export selected ContactUs records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="contact_us_entries.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Name', 'Email', 'Phone Number', 'Message', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.name,
                    record.email,
                    record.phone_number or '',
                    record.message,
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_contact_entries_to_csv.short_description = "Export selected Contact Us entries to CSV"

    def mark_active(self, request, queryset):
        """Mark selected ContactUs entries as active."""
        queryset.update(is_active=True)
        self.message_user(request, "Selected Contact Us entries have been marked as active.")
    mark_active.short_description = "Mark selected Contact Us entries as active"

    def mark_inactive(self, request, queryset):
        """Mark selected ContactUs entries as inactive."""
        queryset.update(is_active=False)
        self.message_user(request, "Selected Contact Us entries have been marked as inactive.")
    mark_inactive.short_description = "Mark selected Contact Us entries as inactive"

    # Default ordering
    ordering = ['-created_at']
# ***** =====  End of Custom Admin Panel Code ===== ***** 