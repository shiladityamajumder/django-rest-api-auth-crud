# Standard Library Imports
import uuid
import random
import string
from datetime import datetime, timedelta

# Django Imports
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext as _
from django.conf import settings

# Local Imports
from app.models import User


# Create your models here.

# ***** =====  Tables in which admin will add daya  ===== *****
# ! This table is for the admin to add different types of services
# ! e.g., oil change, tire rotation, etc.
class ServiceType(models.Model):
    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    # -------------------------------
    # Service Type Metadata
    # -------------------------------
    service_code = models.CharField(max_length=10, unique=True, blank=True)  # Unique code for the service type
    category = models.CharField(max_length=50, blank=True)  # Category of the service (e.g., Maintenance, Repair)
    is_available = models.BooleanField(default=True)  # Indicates if the service is currently available
    average_duration = models.DurationField(null=True, blank=True)  # Average duration of the service
    base_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)  # Base price for the service
    is_popular = models.BooleanField(default=False)  # Indicates if the service is popular

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # Indicates if the service type is active


    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Generate a unique service code if it's a new service type
        if not self.service_code:
            self.service_code = self.generate_service_code()

        # Ensure the service code is unique
        if self.service_code:
            existing_service_types_with_same_code = ServiceType.objects.filter(
                service_code=self.service_code
            ).exclude(id=self.id)

            if existing_service_types_with_same_code.exists():
                raise ValidationError(_('A service type with this service code already exists.'))

        super().save(*args, **kwargs)

    def generate_service_code(self):
        """Generate a unique service code."""
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        while ServiceType.objects.filter(service_code=code).exists():
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return code

    def toggle_availability(self):
        """Toggle the availability of the service type."""
        self.is_available = not self.is_available
        self.save()

    def mark_as_popular(self):
        """Mark the service type as popular."""
        self.is_popular = True
        self.save()

    def unmark_as_popular(self):
        """Unmark the service type as popular."""
        self.is_popular = False
        self.save()

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)


    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def is_service_type_available(service_type_id):
        """Check if a service type is available."""
        try:
            service_type = ServiceType.objects.get(id=service_type_id)
            return service_type.is_available
        except ServiceType.DoesNotExist:
            return False

    @classmethod
    def create_service_type(cls, validated_data):
        """Create a new service type."""
        service_type_data = {
            'name': validated_data['name'],
            'description': validated_data.get('description', ''),
            'category': validated_data.get('category', ''),
            'is_available': validated_data.get('is_available', True),
            'average_duration': validated_data.get('average_duration'),
            'base_price': validated_data.get('base_price'),
            'is_popular': validated_data.get('is_popular', False),
        }

        # Remove None values
        service_type_data = {k: v for k, v in service_type_data.items() if v is not None}

        service_type = cls.objects.create(**service_type_data)
        return service_type

    @classmethod
    def get_popular_services(cls):
        """Retrieve a list of popular service types."""
        return cls.objects.filter(is_popular=True, is_active=True)

    @classmethod
    def get_active_services(cls):
        """Retrieve a list of active service types."""
        return cls.objects.filter(is_active=True)

    @classmethod
    def update_service_type(cls, service_type_id, validated_data):
        """Update an existing service type."""
        try:
            service_type = cls.objects.get(id=service_type_id)
            for attr, value in validated_data.items():
                setattr(service_type, attr, value)
            service_type.save()
            return service_type
        except cls.DoesNotExist:
            raise ValidationError(_('Service type not found.'))

    @classmethod
    def delete_service_type(cls, service_type_id):
        """Delete a service type."""
        try:
            service_type = cls.objects.get(id=service_type_id)
            service_type.hard_delete()
        except cls.DoesNotExist:
            raise ValidationError(_('Service type not found.'))


# ! This table is for the admin to add different types of parts
# ! e.g., engine oil, brake pads, etc.
class Part(models.Model):
    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2)

    # -------------------------------
    # Part Metadata
    # -------------------------------
    part_number = models.CharField(max_length=20, unique=True, blank=True)  # Unique part number
    manufacturer = models.CharField(max_length=100, blank=True)  # Manufacturer of the part
    supplier = models.CharField(max_length=100, blank=True)  # Supplier of the part
    stock_quantity = models.PositiveIntegerField(default=0)  # Current stock quantity
    minimum_stock_level = models.PositiveIntegerField(default=10)  # Minimum stock level for reordering
    is_available = models.BooleanField(default=True)  # Indicates if the part is available
    warranty_period = models.DurationField(null=True, blank=True)  # Warranty period for the part
    is_critical = models.BooleanField(default=False)  # Indicates if the part is critical for operations

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # Indicates if the part is active

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Generate a unique part number if it's a new part
        if not self.part_number:
            self.part_number = self.generate_part_number()
        
        # Ensure the part number is unique
        if self.part_number:
            existing_parts_with_same_number = Part.objects.filter(
                part_number=self.part_number
            ).exclude(id=self.id)

            if existing_parts_with_same_number.exists():
                raise ValidationError(_('A part with this part number already exists.'))

        super().save(*args, **kwargs)

    def generate_part_number(self):
        """Generate a unique part number."""
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        while Part.objects.filter(part_number=code).exists():
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return code

    def toggle_availability(self):
        """Toggle the availability of the part."""
        self.is_available = not self.is_available
        self.save()

    def mark_as_critical(self):
        """Mark the part as critical."""
        self.is_critical = True
        self.save()

    def unmark_as_critical(self):
        """Unmark the part as critical."""
        self.is_critical = False
        self.save()

    def check_stock_level(self):
        """Check if the stock level is below the minimum threshold."""
        return self.stock_quantity < self.minimum_stock_level

    def restock(self, quantity):
        """Restock the part by adding the specified quantity."""
        if quantity > 0:
            self.stock_quantity += quantity
            self.save()

    def consume(self, quantity):
        """Consume the part by reducing the specified quantity."""
        if quantity > 0 and self.stock_quantity >= quantity:
            self.stock_quantity -= quantity
            self.save()
        else:
            raise ValidationError(_('Insufficient stock to consume the specified quantity.'))

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)

    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def is_part_available(part_id):
        """Check if a part is available."""
        try:
            part = Part.objects.get(id=part_id)
            return part.is_available
        except Part.DoesNotExist:
            return False

    @classmethod
    def create_part(cls, validated_data):
        """Create a new part."""
        part_data = {
            'name': validated_data['name'],
            'description': validated_data.get('description', ''),
            'cost': validated_data['cost'],
            'manufacturer': validated_data.get('manufacturer', ''),
            'supplier': validated_data.get('supplier', ''),
            'stock_quantity': validated_data.get('stock_quantity', 0),
            'minimum_stock_level': validated_data.get('minimum_stock_level', 10),
            'is_available': validated_data.get('is_available', True),
            'warranty_period': validated_data.get('warranty_period'),
            'is_critical': validated_data.get('is_critical', False),
        }

        # Remove None values
        part_data = {k: v for k, v in part_data.items() if v is not None}

        part = cls.objects.create(**part_data)
        return part

    @classmethod
    def get_active_parts(cls):
        """Retrieve a list of active parts."""
        return cls.objects.filter(is_active=True)

    @classmethod
    def update_part(cls, part_id, validated_data):
        """Update an existing part."""
        try:
            part = cls.objects.get(id=part_id)
            for attr, value in validated_data.items():
                setattr(part, attr, value)
            part.save()
            return part
        except cls.DoesNotExist:
            raise ValidationError(_('Part not found.'))

    @classmethod
    def delete_part(cls, part_id):
        """Delete a part."""
        try:
            part = cls.objects.get(id=part_id)
            part.hard_delete()
        except cls.DoesNotExist:
            raise ValidationError(_('Part not found.'))
# ***** =====  END  ===== *****


# ***** =====  Tables in which user_type=="customer" add his car details  ===== *****
# ! This table is for the customer to add their vehicle details
# ! e.g., car make, model, year, etc.
class Vehicle(models.Model):
    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'user_type': 'customer'})
    make = models.CharField(max_length=100)  # e.g., Toyota, Ford
    model = models.CharField(max_length=100)
    year = models.PositiveIntegerField()
    registration_number = models.CharField(max_length=50, unique=True)
    vin = models.CharField(max_length=100, blank=True)  # Vehicle Identification Number
    color = models.CharField(max_length=30, blank=True)

    # -------------------------------
    # Vehicle Metadata
    # -------------------------------
    mileage = models.PositiveIntegerField(null=True, blank=True)  # Current mileage of the vehicle
    fuel_type = models.CharField(max_length=20, blank=True)  # e.g., Petrol, Diesel, Electric
    transmission_type = models.CharField(max_length=20, blank=True)  # e.g., Manual, Automatic
    engine_capacity = models.CharField(max_length=20, blank=True)  # e.g., 1.6L, 2.0L
    insurance_provider = models.CharField(max_length=100, blank=True)  # Insurance provider
    insurance_policy_number = models.CharField(max_length=50, blank=True)  # Insurance policy number
    insurance_expiry_date = models.DateField(null=True, blank=True)  # Insurance expiry date
    is_insured = models.BooleanField(default=False)  # Indicates if the vehicle is insured

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # Indicates if the vehicle is active

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return f"{self.make} {self.model} ({self.registration_number})"

    def save(self, *args, **kwargs):
        # Ensure the registration number is unique
        if self.registration_number:
            existing_vehicles_with_same_registration = Vehicle.objects.filter(
                registration_number=self.registration_number
            ).exclude(id=self.id)

            if existing_vehicles_with_same_registration.exists():
                raise ValidationError(_('A vehicle with this registration number already exists.'))

        super().save(*args, **kwargs)

    def toggle_insurance_status(self):
        """Toggle the insurance status of the vehicle."""
        self.is_insured = not self.is_insured
        self.save()

    def update_mileage(self, new_mileage):
        """Update the mileage of the vehicle."""
        if new_mileage >= 0:
            self.mileage = new_mileage
            self.save()
        else:
            raise ValidationError(_('Mileage cannot be negative.'))

    def is_insurance_expired(self):
        """Check if the vehicle's insurance is expired."""
        if self.insurance_expiry_date:
            from datetime import date
            return self.insurance_expiry_date < date.today()
        return False

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)

    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def is_vehicle_active(vehicle_id):
        """Check if a vehicle is active."""
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
            return vehicle.is_active
        except Vehicle.DoesNotExist:
            return False

    @classmethod
    def create_vehicle(cls, validated_data):
        """Create a new vehicle."""
        vehicle_data = {
            'customer': validated_data['customer'],
            'make': validated_data['make'],
            'model': validated_data['model'],
            'year': validated_data['year'],
            'registration_number': validated_data['registration_number'],
            'vin': validated_data.get('vin'),
            'color': validated_data.get('color'),
            'mileage': validated_data.get('mileage'),
            'fuel_type': validated_data.get('fuel_type'),
            'trans mission_type': validated_data.get('transmission_type'),
            'engine_capacity': validated_data.get('engine_capacity'),
            'insurance_provider': validated_data.get('insurance_provider'),
            'insurance_policy_number': validated_data.get('insurance_policy_number'),
            'insurance_expiry_date': validated_data.get('insurance_expiry_date'),
            'is_insured': validated_data.get('is_insured', False),
        }

        # Remove None values
        vehicle_data = {k: v for k, v in vehicle_data.items() if v is not None}

        vehicle = cls.objects.create(**vehicle_data)
        return vehicle

    @classmethod
    def get_active_vehicles(cls):
        """Retrieve a list of active vehicles."""
        return cls.objects.filter(is_active=True)

    @classmethod
    def update_vehicle(cls, vehicle_id, validated_data):
        """Update an existing vehicle."""
        try:
            vehicle = cls.objects.get(id=vehicle_id)
            for attr, value in validated_data.items():
                setattr(vehicle, attr, value)
            vehicle.save()
            return vehicle
        except cls.DoesNotExist:
            raise ValidationError(_('Vehicle not found.'))

    @classmethod
    def delete_vehicle(cls, vehicle_id):
        """Delete a vehicle."""
        try:
            vehicle = cls.objects.get(id=vehicle_id)
            vehicle.hard_delete()
        except cls.DoesNotExist:
            raise ValidationError(_('Vehicle not found.'))
# ***** =====  END  ===== *****


# ***** =====  Tables for User Related Data  ===== *****
# ! This table is for the customer to add their booking details
# ! Added by Backend API 
# ! e.g., booking date, service type, etc.
class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ]

    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        limit_choices_to={'user_type': 'customer'},
        related_name='customer_bookings'  # Unique related_name
    )
    mechanic = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, blank=True, 
        limit_choices_to={'user_type': 'mechanic'},
        related_name='mechanic_bookings'  # Unique related_name
    )
    vehicle = models.ForeignKey('Vehicle', on_delete=models.CASCADE)
    service_type = models.ForeignKey('ServiceType', on_delete=models.SET_NULL, null=True)
    parts_required = models.ManyToManyField('Part', blank=True)
    scheduled_datetime = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    location_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # -------------------------------
    # Booking Metadata
    # -------------------------------
    booking_code = models.CharField(max_length=10, unique=True, blank=True)  # Unique booking code
    estimated_duration = models.DurationField(null=True, blank=True)  # Estimated duration of the service
    actual_start_time = models.DateTimeField(null=True, blank=True)  # Actual start time of the service
    actual_end_time = models.DateTimeField(null=True, blank=True)  # Actual end time of the service
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)  # Total cost of the booking
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    is_urgent = models.BooleanField(default=False)  # Indicates if the booking is urgent
    is_recurring = models.BooleanField(default=False)  # Indicates if the booking is recurring
    recurrence_interval = models.DurationField(null=True, blank=True)  # Recurrence interval for recurring bookings
    next_recurrence_date = models.DateTimeField(null=True, blank=True)  # Next recurrence date for recurring bookings
    cancellation_reason = models.TextField(blank=True)  # Reason for cancellation

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # add is_active field

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return f"Booking by {self.customer.email} - {self.scheduled_datetime}"

    def save(self, *args, **kwargs):
        # Generate a unique booking code if it's a new booking
        if not self.booking_code:
            self.booking_code = self.generate_booking_code()
        
        # Ensure the booking code is unique
        if self.booking_code:
            existing_bookings_with_same_code = Booking.objects.filter(
                booking_code=self.booking_code
            ).exclude(id=self.id)

            if existing_bookings_with_same_code.exists():
                raise ValidationError(_('A booking with this booking code already exists.'))

        # Validate scheduled_datetime is in the future
        if self.scheduled_datetime and self.scheduled_datetime < datetime.now():
            raise ValidationError(_('Scheduled datetime must be in the future.'))

        super().save(*args, **kwargs)

    def generate_booking_code(self):
        """Generate a unique booking code."""
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        return code

    def mark_as_completed(self):
        """Mark the booking as completed and set the actual end time."""
        self.status = 'completed'
        self.actual_end_time = datetime.now()
        self.save()

    def cancel_booking(self, reason=None):
        """Cancel the booking and record the reason."""
        self.status = 'cancelled'
        self.cancellation_reason = reason
        self.save()

    def is_booking_urgent(self):
        """Check if the booking is marked as urgent."""
        return self.is_urgent

    def schedule_next_recurrence(self):
        """Schedule the next recurrence for recurring bookings."""
        if self.is_recurring and self.recurrence_interval:
            self.next_recurrence_date = self.scheduled_datetime + self.recurrence_interval
            self.save()

    def calculate_total_cost(self):
        """Calculate the total cost based on service type and parts required."""
        service_cost = self.service_type.cost if self.service_type else 0
        parts_cost = sum(part.cost for part in self.parts_required.all())
        self.total_cost = service_cost + parts_cost
        self.save()

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()

    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)

    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def get_active_bookings():
        """Retrieve a list of active bookings."""
        return Booking.objects.filter(is_active=True)

    @classmethod
    def create_booking(cls, validated_data):
        """Create a new booking."""
        booking = cls.objects.create(**validated_data)
        booking.calculate_total_cost()  # Calculate cost after creation
        return booking

    @classmethod
    def update_booking(cls, booking_id, validated_data):
        """Update an existing booking."""
        try:
            booking = cls.objects.get(id=booking_id)
            for attr, value in validated_data.items():
                setattr(booking, attr, value)
            booking.save()
            return booking
        except cls.DoesNotExist:
            raise ValidationError(_('Booking not found.'))

    @classmethod
    def delete_booking(cls, booking_id):
        """Delete a booking."""
        try:
            booking = cls.objects.get(id=booking_id)
            booking.hard_delete()
        except cls.DoesNotExist:
            raise ValidationError(_('Booking not found.'))


# ! This table is for the customer to add their review details
# ! Added by Backend API    
# ! e.g., booking id, rating, feedback, etc.
class Review(models.Model):
    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.OneToOneField('Booking', on_delete=models.CASCADE)
    rating = models.DecimalField(max_digits=3, decimal_places=1)  # Allows ratings like 3.5, 2.5
    feedback = models.TextField(blank=True)

    # -------------------------------
    # Review Metadata
    # -------------------------------
    is_anonymous = models.BooleanField(default=False)  # Indicates if the review is anonymous
    is_approved = models.BooleanField(default=False)  # Indicates if the review is approved by admin
    is_flagged = models.BooleanField(default=False)  # Indicates if the review is flagged for inappropriate content
    flagged_reason = models.TextField(blank=True)  # Reason for flagging the review

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # Indicates if the review is active

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return f"Review for {self.booking}"

    def save(self, *args, **kwargs):
        # Ensure the rating is within the valid range (1.0 to 5.0)
        if self.rating < 1.0 or self.rating > 5.0:
            raise ValidationError(_('Rating must be between 1.0 and 5.0.'))

        # Ensure the booking is completed before allowing a review
        if self.booking.status != 'completed':
            raise ValidationError(_('Reviews can only be submitted for completed bookings.'))

        super().save(*args, **kwargs)

    def approve_review(self):
        """Mark the review as approved."""
        self.is_approved = True
        self.save()

    def flag_review(self, reason=None):
        """Flag the review for inappropriate content and record the reason."""
        self.is_flagged = True
        self.flagged_reason = reason
        self.save()

    def unflag_review(self):
        """Unflag the review."""
        self.is_flagged = False
        self.flagged_reason = ''
        self.save()

    def toggle_anonymous(self):
        """Toggle the anonymous status of the review."""
        self.is_anonymous = not self.is_anonymous
        self.save()

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)

    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def get_approved_reviews():
        """Retrieve a list of approved reviews."""
        return Review.objects.filter(is_approved=True, is_active=True)

    @classmethod
    def create_review(cls, validated_data):
        """Create a new review."""
        review = cls.objects.create(**validated_data)
        return review

    @classmethod
    def update_review(cls, review_id, validated_data):
        """Update an existing review."""
        try:
            review = cls.objects.get(id=review_id)
            for attr, value in validated_data.items():
                setattr(review, attr, value)
            review.save()
            return review
        except cls.DoesNotExist:
            raise ValidationError(_('Review not found.'))

    @classmethod
    def delete_review(cls, review_id):
        """Delete a review."""
        try:
            review = cls.objects.get(id=review_id)
            review.hard_delete()
        except cls.DoesNotExist:
            raise ValidationError(_('Review not found.'))


# ! This table is for the customer to add their rating details
# ! Added by Backend API
# ! e.g., mechanic id, rating, feedback, etc.
class MechanicRating(models.Model):
    RATING_CHOICES = [
        (1.0, '1.0 - Poor'),
        (1.5, '1.5'),
        (2.0, '2.0 - Fair'),
        (2.5, '2.5'),
        (3.0, '3.0 - Average'),
        (3.5, '3.5'),
        (4.0, '4.0 - Good'),
        (4.5, '4.5'),
        (5.0, '5.0 - Excellent'),
    ]

    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mechanic = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        limit_choices_to={'user_type': 'mechanic'},
        related_name='mechanic_ratings'
    )
    rating = models.DecimalField(max_digits=3, decimal_places=1, choices=RATING_CHOICES)
    feedback = models.TextField(blank=True)
    reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='given_ratings'
    )

    # -------------------------------
    # Default Fields
    # -------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # Indicates if the rating is active

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return f"Rating {self.rating} for {self.mechanic.email}"

    def save(self, *args, **kwargs):
        # Ensure the mechanic is of type 'mechanic'
        if self.mechanic.user_type != 'mechanic':
            raise ValidationError(_('Only mechanics can be rated.'))

        # Ensure the rating is within the valid range (1.0 to 5.0)
        if self.rating < 1.0 or self.rating > 5.0:
            raise ValidationError(_('Rating must be between 1.0 and 5.0.'))

        # Save the rating
        super().save(*args, **kwargs)

        # Update the mechanic's average_rating and total_ratings
        self.update_mechanic_rating()

    def update_mechanic_rating(self):
        """Update the mechanic's average_rating and total_ratings."""
        mechanic = self.mechanic
        ratings = MechanicRating.objects.filter(mechanic=mechanic, is_active=True)
        total_ratings = ratings.count()
        total_sum = sum(rating.rating for rating in ratings)

        if total_ratings > 0:
            mechanic.average_rating = total_sum / total_ratings
        else:
            mechanic.average_rating = 0.0

        mechanic.total_ratings = total_ratings
        mechanic.save()

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
        self.update_mechanic_rating()  # Recalculate the mechanic's rating after deletion
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self.update_mechanic_rating()  # Recalculate the mechanic's rating after deletion

    # -------------------------------
    # Static & Class Methods
    # -------------------------------
    @staticmethod
    def get_average_rating(mechanic_id):
        """Get the average rating for a mechanic."""
        try:
            mechanic = User.objects.get(id=mechanic_id, user_type='mechanic')
            return mechanic.average_rating
        except User.DoesNotExist:
            raise ValidationError(_('Mechanic not found.'))

    @classmethod
    def create_rating(cls, mechanic_id, rating, feedback=None, reviewer=None):
        """Create a new rating for a mechanic."""
        mechanic = User.objects.get(id=mechanic_id , user_type='mechanic')
        new_rating = cls(mechanic=mechanic, rating=rating, feedback=feedback, reviewer=reviewer)
        new_rating.save()
        return new_rating

    @classmethod
    def update_rating(cls, rating_id, new_rating_value):
        """Update an existing rating."""
        rating_instance = cls.objects.get(id=rating_id)
        rating_instance.rating = new_rating_value
        rating_instance.save()
        return rating_instance

    @classmethod
    def delete_rating(cls, rating_id):
        """Delete a rating."""
        rating_instance = cls.objects.get(id=rating_id)
        rating_instance.hard_delete()  # Use hard delete to remove the rating
# ***** =====  END  ===== *****