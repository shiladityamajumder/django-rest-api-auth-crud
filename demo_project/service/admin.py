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
        ServiceType, Part, Vehicle, 
        Booking, Review, MechanicRating, 
    )


# Register your models here.


# ***** =====  Custom Admin Panel Code ===== *****
# ! Custom ServiceTypeAdmin Admin Panel Code
@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    """Custom admin class for the ServiceType model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'name', 'service_code', 'category', 'is_available', 
        'average_duration', 'base_price', 'is_popular', 
        'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_available', 'is_popular', 'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'name', 'service_code', 'category', 'description'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('name', 'service_code', 'description', 'category')
        }),
        ('Service Details', {
            'fields': ('is_available', 'average_duration', 'base_price', 'is_popular')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_service_types_to_csv', 'mark_available', 'mark_unavailable', 'mark_popular', 'unmark_popular']

    def export_service_types_to_csv(self, request, queryset):
        """Export selected ServiceType records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="service_types.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Name', 'Service Code', 'Category', 'Description', 
                'Is Available', 'Average Duration', 'Base Price', 'Is Popular', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.name,
                    record.service_code or '',
                    record.category or '',
                    record.description or '',
                    record.is_available,
                    record.average_duration or '',
                    record.base_price or '',
                    record.is_popular,
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_service_types_to_csv.short_description = "Export selected Service Types to CSV"

    def mark_available(self, request, queryset):
        """Mark selected ServiceTypes as available."""
        queryset.update(is_available=True)
        self.message_user(request, "Selected Service Types have been marked as available.")
    mark_available.short_description = "Mark selected Service Types as available"

    def mark_unavailable(self, request, queryset):
        """Mark selected ServiceTypes as unavailable."""
        queryset.update(is_available=False)
        self.message_user(request, "Selected Service Types have been marked as unavailable.")
    mark_unavailable.short_description = "Mark selected Service Types as unavailable"

    def mark_popular(self, request, queryset):
        """Mark selected ServiceTypes as popular."""
        queryset.update(is_popular=True)
        self.message_user(request, "Selected Service Types have been marked as popular.")
    mark_popular.short_description = "Mark selected Service Types as popular"

    def unmark_popular(self, request, queryset):
        """Unmark selected ServiceTypes as popular."""
        queryset.update(is_popular=False)
        self.message_user(request, "Selected Service Types have been unmarked as popular.")
    unmark_popular.short_description = "Unmark selected Service Types as popular"

    # Default ordering
    ordering = ['-created_at']


# ! Custom PartAdmin Admin Panel Code
@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    """Custom admin class for the Part model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'name', 'part_number', 'manufacturer', 'supplier', 
        'stock_quantity', 'minimum_stock_level', 'is_available', 
        'warranty_period', 'is_critical', 'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_available', 'is_critical', 'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'name', 'part_number', 'manufacturer', 'supplier', 'description'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('name', 'part_number', 'description', 'cost')
        }),
        ('Part Details', {
            'fields': ('manufacturer', 'supplier', 'stock_quantity', 'minimum_stock_level')
        }),
        ('Status', {
            'fields': ('is_available', 'warranty_period', 'is_critical')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_parts_to_csv', 'mark_available', 'mark_unavailable', 'mark_critical', 'unmark_critical', 'restock_parts']

    def export_parts_to_csv(self, request, queryset):
        """Export selected Part records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="parts.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Name', 'Part Number', 'Description', 'Cost', 
                'Manufacturer', 'Supplier', 'Stock Quantity', 'Minimum Stock Level', 
                'Is Available', 'Warranty Period', 'Is Critical', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.name,
                    record.part_number or '',
                    record.description or '',
                    record.cost,
                    record.manufacturer or '',
                    record.supplier or '',
                    record.stock_quantity,
                    record.minimum_stock_level,
                    record.is_available,
                    record.warranty_period or '',
                    record.is_critical,
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_parts_to_csv.short_description = "Export selected Parts to CSV"

    def mark_available(self, request, queryset):
        """Mark selected Parts as available."""
        queryset.update(is_available=True)
        self.message_user(request, "Selected Parts have been marked as available.")
    mark_available.short_description = "Mark selected Parts as available"

    def mark_unavailable(self, request, queryset):
        """Mark selected Parts as unavailable."""
        queryset.update(is_available=False)
        self.message_user(request, "Selected Parts have been marked as unavailable.")
    mark_unavailable.short_description = "Mark selected Parts as unavailable"

    def mark_critical(self, request, queryset):
        """Mark selected Parts as critical."""
        queryset .update(is_critical=True)
        self.message_user(request, "Selected Parts have been marked as critical.")
    mark_critical.short_description = "Mark selected Parts as critical"

    def unmark_critical(self, request, queryset):
        """Unmark selected Parts as critical."""
        queryset.update(is_critical=False)
        self.message_user(request, "Selected Parts have been unmarked as critical.")
    unmark_critical.short_description = "Unmark selected Parts as critical"

    def restock_parts(self, request, queryset):
        """Restock selected Parts by a specified quantity."""
        # Assuming a fixed quantity for demonstration; this can be modified to take user input
        quantity = 10
        for part in queryset:
            part.restock(quantity)
        self.message_user(request, f"Selected Parts have been restocked by {quantity} units.")
    restock_parts.short_description = "Restock selected Parts"

    # Default ordering
    ordering = ['-created_at']


# ! Custom VehicleAdmin Admin Panel Code
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    """Custom admin class for the Vehicle model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'customer', 'make', 'model', 'year', 'registration_number', 
        'vin', 'color', 'mileage', 'fuel_type', 'transmission_type', 
        'engine_capacity', 'is_insured', 'insurance_expiry_date', 
        'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_insured', 'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'customer__email', 'make', 'model', 'registration_number', 'vin'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('customer', 'make', 'model', 'year', 'registration_number', 'vin', 'color')
        }),
        ('Vehicle Details', {
            'fields': ('mileage', 'fuel_type', 'transmission_type', 'engine_capacity')
        }),
        ('Insurance Information', {
            'fields': ('insurance_provider', 'insurance_policy_number', 'insurance_expiry_date', 'is_insured')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_vehicles_to_csv', 'mark_insured', 'mark_uninsured', 'mark_active', 'mark_inactive']

    def export_vehicles_to_csv(self, request, queryset):
        """Export selected Vehicle records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="vehicles.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Customer Email', 'Make', 'Model', 'Year', 'Registration Number', 
                'VIN', 'Color', 'Mileage', 'Fuel Type', 'Transmission Type', 
                'Engine Capacity', 'Is Insured', 'Insurance Expiry Date', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.customer.email if record.customer else '',  # Customer email
                    record.make,
                    record.model,
                    record.year,
                    record.registration_number,
                    record.vin or '',
                    record.color or '',
                    record.mileage or '',
                    record.fuel_type or '',
                    record.transmission_type or '',
                    record.engine_capacity or '',
                    record.is_insured,
                    record.insurance_expiry_date.strftime('%Y-%m-%d') if record.insurance_expiry_date else '',
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_vehicles_to_csv.short_description = "Export selected Vehicles to CSV"

    def mark_insured(self, request, queryset):
        """Mark selected Vehicles as insured."""
        queryset.update(is_insured=True)
        self.message_user(request, "Selected Vehicles have been marked as insured.")
    mark_insured.short_description = "Mark selected Vehicles as insured"

    def mark_uninsured(self, request, queryset):
        """Mark selected Vehicles as uninsured."""
        queryset.update(is_insured=False)
        self.message_user(request, "Selected Vehicles have been marked as uninsured.")
    mark_uninsured.short_description = "Mark selected Vehicles as uninsured"

    def mark_active(self, request, queryset):
        """Mark selected Vehicles as active."""
        queryset.update(is_active=True)
        self.message_user(request, "Selected Vehicles have been marked as active.")
    mark_active.short_description = "Mark selected Vehicles as active"

    def mark_inactive(self, request, queryset):
        """Mark selected Vehicles as inactive."""
        queryset.update(is_active=False)
        self.message_user(request, "Selected Vehicles have been marked as inactive.")
    mark_inactive.short_description = "Mark selected Vehicles as inactive"

    # Default ordering
    ordering = ['-created_at']


# ! Custom BookingAdmin Admin Panel Code
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    """Custom admin class for the Booking model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'customer', 'mechanic', 'vehicle', 'service_type', 
        'scheduled_datetime', 'status', 'payment_status', 'total_cost', 
        'is_urgent', 'is_recurring', 'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'status', 'payment_status', 'is_urgent', 'is_recurring', 'is_active', 
        ('scheduled_datetime', DateRangeFilter),  # Date range filter for scheduled_datetime
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'customer__email', 'mechanic__email', 'vehicle__registration_number', 
        'service_type__name', 'booking_code'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('customer', 'mechanic', 'vehicle', 'service_type', 'parts_required')
        }),
        ('Booking Details', {
            'fields': ('scheduled_datetime', 'status', 'notes', 'location_latitude', 'location_longitude')
        }),
        ('Payment Information', {
            'fields': ('total_cost', 'payment_status')
        }),
        ('Recurrence Information', {
            'fields': ('is_recurring', 'recurrence_interval', 'next_recurrence_date'),
            'classes': ('collapse',)  # Collapsible section
        }),
        ('Urgency Information', {
            'fields': ('is_urgent',),
        }),
        ('Cancellation Information', {
            'fields': ('cancellation_reason',),
            'classes': ('collapse',)  # Collapsible section
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_bookings_to_csv', 'mark_completed', 'mark_cancelled', 'mark_paid', 'mark_unpaid', 'mark_urgent', 'unmark_urgent']

    def export_bookings_to_csv(self, request, queryset):
        """Export selected Booking records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="bookings.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Customer Email', 'Mechanic Email', 'Vehicle Registration Number', 
                'Service Type', 'Scheduled Datetime', 'Status', 'Payment Status', 
                'Total Cost', 'Is Urgent', 'Is Recurring', 'Created At', 
                'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.customer.email if record.customer else '',  # Customer email
                    record.mechanic.email if record.mechanic else '',  # Mechanic email
                    record.vehicle.registration_number if record.vehicle else '',  # Vehicle registration number
                    record.service_type.name if record.service_type else '',  # Service type
                    record.scheduled_datetime.strftime('%Y-%m-%d %H:%M:%S'),
                    record.status,
                    record.payment_status,
                    record.total_cost,
                    record.is_urgent,
                    record.is_recurring,
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime ('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_bookings_to_csv.short_description = "Export selected Bookings to CSV"

    def mark_completed(self, request, queryset):
        """Mark selected Bookings as completed."""
        for booking in queryset:
            booking.mark_as_completed()
        self.message_user(request, "Selected Bookings have been marked as completed.")
    mark_completed.short_description = "Mark selected Bookings as completed"

    def mark_cancelled(self, request, queryset):
        """Mark selected Bookings as cancelled."""
        for booking in queryset:
            booking.cancel_booking()
        self.message_user(request, "Selected Bookings have been marked as cancelled.")
    mark_cancelled.short_description = "Mark selected Bookings as cancelled"

    def mark_paid(self, request, queryset):
        """Mark selected Bookings as paid."""
        queryset.update(payment_status='paid')
        self.message_user(request, "Selected Bookings have been marked as paid.")
    mark_paid.short_description = "Mark selected Bookings as paid"

    def mark_unpaid(self, request, queryset):
        """Mark selected Bookings as unpaid."""
        queryset.update(payment_status='unpaid')
        self.message_user(request, "Selected Bookings have been marked as unpaid.")
    mark_unpaid.short_description = "Mark selected Bookings as unpaid"

    def mark_urgent(self, request, queryset):
        """Mark selected Bookings as urgent."""
        queryset.update(is_urgent=True)
        self.message_user(request, "Selected Bookings have been marked as urgent.")
    mark_urgent.short_description = "Mark selected Bookings as urgent"

    def unmark_urgent(self, request, queryset):
        """Unmark selected Bookings as urgent."""
        queryset.update(is_urgent=False)
        self.message_user(request, "Selected Bookings have been unmarked as urgent.")
    unmark_urgent.short_description = "Unmark selected Bookings as urgent"

    # Default ordering
    ordering = ['-created_at']


# ! Custom ReviewAdmin Admin Panel Code
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Custom admin class for the Review model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'booking', 'rating', 'is_anonymous', 'is_approved', 
        'is_flagged', 'created_at', 'last_modified_at', 'is_active'
    )

    # Filters
    list_filter = (
        'is_anonymous', 'is_approved', 'is_flagged', 'is_active', 
        ('created_at', DateRangeFilter),  # Date range filter for created_at
        ('last_modified_at', DateRangeFilter),  # Date range filter for last_modified_at
    )

    # Searchable fields
    search_fields = (
        'booking__id', 'feedback', 'flagged_reason'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('booking', 'rating', 'feedback')
        }),
        ('Review Metadata', {
            'fields': ('is_anonymous', 'is_approved', 'is_flagged', 'flagged_reason')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_reviews_to_csv', 'approve_reviews', 'flag_reviews', 'unflag_reviews', 'toggle_anonymous']

    def export_reviews_to_csv(self, request, queryset):
        """Export selected Review records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="reviews.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Booking ID', 'Rating', 'Feedback', 'Is Anonymous', 
                'Is Approved', 'Is Flagged', 'Flagged Reason', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.booking.id if record.booking else '',  # Booking ID
                    record.rating,
                    record.feedback or '',
                    record.is_anonymous,
                    record.is_approved,
                    record.is_flagged,
                    record.flagged_reason or '',
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_reviews_to_csv.short_description = "Export selected Reviews to CSV"

    def approve_reviews(self, request, queryset):
        """Mark selected Reviews as approved."""
        for review in queryset:
            review.approve_review()
        self.message_user(request, "Selected Reviews have been marked as approved.")
    approve_reviews.short_description = "Mark selected Reviews as approved"

    def flag_reviews(self, request, queryset):
        """Flag selected Reviews for inappropriate content."""
        for review in queryset:
            review.flag_review("Flagged by admin")
        self.message_user(request, "Selected Reviews have been flagged.")
    flag_reviews.short_description = "Flag selected Reviews"

    def unflag_reviews(self, request, queryset):
        """Unflag selected Reviews."""
        for review in queryset:
            review.unflag_review()
        self.message_user(request, "Selected Reviews have been unflagged.")
    unflag_reviews.short_description = "Unflag selected Reviews"

    def toggle_anonymous(self, request, queryset):
        """Toggle the anonymous status of selected Reviews."""
        for review in queryset:
            review.toggle_anonymous()
        self.message_user(request, "Selected Reviews have had their anonymous status toggled.")
    toggle_anonymous.short_description = "Toggle anonymous status for selected Reviews"

    # Default ordering
    ordering = ['-created_at']


# ! Custom MechanicRatingAdmin Admin Panel Code
@admin.register(MechanicRating)
class MechanicRatingAdmin(admin.ModelAdmin):
    """Custom admin class for the MechanicRating model with CSV export functionality."""

    # Fields to display in the admin list view
    list_display = (
        'id', 'mechanic', 'rating', 'feedback', 'reviewer', 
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
        'mechanic__email', 'reviewer__email', 'feedback'
    )

    # Fields to display as read-only
    readonly_fields = ('created_at', 'last_modified_at')

    # Fieldsets for organized form layout
    fieldsets = (
        (None, {
            'fields': ('mechanic', 'rating', 'feedback', 'reviewer')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_modified_at'),
        }),
        ('Active Status', {
            'fields': ('is_active',),
        }),
    )

    # Custom actions
    actions = ['export_ratings_to_csv', 'mark_active', 'mark_inactive']

    def export_ratings_to_csv(self, request, queryset):
        """Export selected MechanicRating records to CSV."""
        try:
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="mechanic_ratings.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Mechanic Email', 'Rating', 'Feedback', 'Reviewer Email', 
                'Created At', 'Last Modified At', 'Is Active'
            ])

            for record in queryset:
                writer.writerow([
                    record.id,
                    record.mechanic.email if record.mechanic else '',  # Mechanic email
                    record.rating,
                    record.feedback or '',
                    record.reviewer.email if record.reviewer else '',  # Reviewer email
                    record.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.last_modified_at.strftime('%Y-%m-%d %H:%M:%S'),
                    record.is_active,
                ])

            return response
        except Exception as e:
            self.message_user(request, f"Error during CSV export: {str(e)}", level='error')

    export_ratings_to_csv.short_description = "Export selected Mechanic Ratings to CSV"

    def mark_active(self, request, queryset):
        """Mark selected Mechanic Ratings as active."""
        queryset.update(is_active=True)
        self.message_user(request, "Selected Mechanic Ratings have been marked as active.")
    mark_active.short_description = "Mark selected Mechanic Ratings as active"

    def mark_inactive(self, request, queryset):
        """Mark selected Mechanic Ratings as inactive."""
        queryset.update(is_active=False)
        self.message_user(request, "Selected Mechanic Ratings have been marked as inactive.")
    mark_inactive.short_description = "Mark selected Mechanic Ratings as inactive"

    # Default ordering
    ordering = ['-created_at']
# ***** =====  End of Custom Admin Panel Code ===== *****