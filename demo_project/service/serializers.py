# Django Imports
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

# Third-party Imports
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

# Local Imports
# * Models
from .models import (
        ServiceType, Part, Vehicle, Booking, Review, MechanicRating
    )



# ********** Authentication and User Table related serializers **********
class ServiceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceType
        fields = [
            'id', 'name', 'description', 'service_code', 'category', 
            'is_available', 'average_duration', 'base_price', 
            'is_popular', 'created_at', 'last_modified_at', 'is_active'
        ]
        read_only_fields = ['id', 'service_code', 'created_at', 'last_modified_at', 'is_active']

    def validate(self, data):
        # Ensure the name is unique
        if 'name' in data and ServiceType.objects.filter(name=data['name']).exists():
            raise serializers.ValidationError({"name": "A service type with this name already exists."})

        # Ensure the service code is unique if provided
        if 'service_code' in data and ServiceType.objects.filter(service_code=data['service_code']).exists():
            raise serializers.ValidationError({"service_code": "A service type with this service code already exists."})

        return data

    def create(self, validated_data):
        # Generate a unique service code if not provided
        if 'service_code' not in validated_data:
            validated_data['service_code'] = ServiceType.generate_service_code()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Prevent updating the service code if it already exists
        if 'service_code' in validated_data and instance.service_code:
            raise serializers.ValidationError({"service_code": "Service code cannot be updated once set."})
        return super().update(instance, validated_data)


class PartSerializer(serializers.ModelSerializer):
    class Meta:
        model = Part
        fields = [
            'id', 'name', 'description', 'cost', 'part_number', 'manufacturer', 
            'supplier', 'stock_quantity', 'minimum_stock_level', 'is_available', 
            'warranty_period', 'is_critical', 'created_at', 'last_modified_at', 'is_active'
        ]
        read_only_fields = ['id', 'part_number', 'created_at', 'last_modified_at', 'is_active']

    def validate(self, data):
        # Ensure the name is unique
        if 'name' in data and Part.objects.filter(name=data['name']).exists():
            raise serializers.ValidationError({"name": "A part with this name already exists."})

        # Ensure the part number is unique if provided
        if 'part_number' in data and Part.objects.filter(part_number=data['part_number']).exists():
            raise serializers.ValidationError({"part_number": "A part with this part number already exists."})

        # Ensure stock quantity is not negative
        if 'stock_quantity' in data and data['stock_quantity'] < 0:
            raise serializers.ValidationError({"stock_quantity": "Stock quantity cannot be negative."})

        # Ensure minimum stock level is not negative
        if 'minimum_stock_level' in data and data['minimum_stock_level'] < 0:
            raise serializers.ValidationError({"minimum_stock_level": "Minimum stock level cannot be negative."})

        return data

    def create(self, validated_data):
        # Generate a unique part number if not provided
        if 'part_number' not in validated_data:
            validated_data['part_number'] = Part.generate_part_number()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Prevent updating the part number if it already exists
        if 'part_number' in validated_data and instance.part_number:
            raise serializers.ValidationError({"part_number": "Part number cannot be updated once set."})
        return super().update(instance, validated_data)


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            'id', 'customer', 'make', 'model', 'year', 'registration_number', 
            'vin', 'color', 'mileage', 'fuel_type', 'transmission_type', 
            'engine_capacity', 'insurance_provider', 'insurance_policy_number', 
            'insurance_expiry_date', 'is_insured', 'created_at', 
            'last_modified_at', 'is_active'
        ]

        read_only_fields = ['id', 'created_at', 'last_modified_at', 'is_active']

    def validate(self, data):
        # Ensure the registration number is unique
        if 'registration_number' in data and Vehicle.objects.filter(registration_number=data['registration_number']).exists():
            raise serializers.ValidationError({"registration_number": "A vehicle with this registration number already exists."})

        return data

    def create(self, validated_data):
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Prevent updating the registration number if it already exists
        if 'registration_number' in validated_data and instance.registration_number:
            raise serializers.ValidationError({"registration_number": "Registration number cannot be updated once set."})
        return super().update(instance, validated_data)


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = [
            'id', 'customer', 'mechanic', 'vehicle', 'service_type', 'parts_required', 
            'scheduled_datetime', 'status', 'notes', 'location_latitude', 'location_longitude', 
            'booking_code', 'estimated_duration', 'actual_start_time', 'actual_end_time', 
            'total_cost', 'payment_status', 'is_urgent', 'is_recurring', 'recurrence_interval', 
            'next_recurrence_date', 'cancellation_reason', 'created_at', 'last_modified_at', 
            'is_active'
        ]
        read_only_fields = [
            'id', 'booking_code', 'created_at', 'last_modified_at', 'is_active', 
            'total_cost', 'actual_start_time', 'actual_end_time'
        ]

    def validate(self, data):
        # Ensure scheduled_datetime is in the future
        if 'scheduled_datetime' in data and data['scheduled_datetime'] < timezone.now():
            raise serializers.ValidationError({"scheduled_datetime": "Scheduled datetime must be in the future."})

        # Ensure the customer is of type 'customer'
        if 'customer' in data and data['customer'].user_type != 'customer':
            raise serializers.ValidationError({"customer": "Only customers can create bookings."})

        # Ensure the mechanic is of type 'mechanic' if provided
        if 'mechanic' in data and data['mechanic'] and data['mechanic'].user_type != 'mechanic':
            raise serializers.ValidationError({"mechanic": "Only mechanics can be assigned to bookings."})

        return data

    def create(self, validated_data):
        # Generate a unique booking code
        validated_data['booking_code'] = Booking.generate_booking_code()
        booking = super().create(validated_data)
        booking.calculate_total_cost()  # Calculate total cost after creation
        return booking

    def update(self, instance, validated_data):
        # Prevent updating the booking code
        if 'booking_code' in validated_data:
            raise serializers.ValidationError({"booking_code": "Booking code cannot be updated."})
        return super().update(instance, validated_data)


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = [
            'id', 'booking', 'rating', 'feedback', 'is_anonymous', 'is_approved', 
            'is_flagged', 'flagged_reason', 'created_at', 'last_modified_at', 'is_active'
        ]
        read_only_fields = [
            'id', 'created_at', 'last_modified_at', 'is_active', 'is_approved', 
            'is_flagged', 'flagged_reason'
        ]

    def validate(self, data):
        # Ensure the rating is between 1.0 and 5.0
        if 'rating' in data and (data['rating'] < 1.0 or data['rating'] > 5.0):
            raise serializers.ValidationError({"rating": "Rating must be between 1.0 and 5.0."})

        # Ensure the booking is completed
        if 'booking' in data and data['booking'].status != 'completed':
            raise serializers.ValidationError({"booking": "Reviews can only be submitted for completed bookings."})

        return data

    def create(self, validated_data):
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # Prevent updating the booking
        if 'booking' in validated_data:
            raise serializers.ValidationError({"booking": "Booking cannot be updated."})
        return super().update(instance, validated_data)


class MechanicRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = MechanicRating
        fields = [
            'id', 'mechanic', 'rating', 'feedback', 'reviewer', 'created_at', 
            'last_modified_at', 'is_active'
        ]
        read_only_fields = ['id', 'created_at', 'last_modified_at', 'is_active']

    def validate(self, data):
        # Ensure the mechanic is of type 'mechanic'
        if 'mechanic' in data and data['mechanic'].user_type != 'mechanic':
            raise serializers.ValidationError({"mechanic": "Only mechanics can be rated."})

        # Ensure the rating is between 1.0 and 5.0
        if 'rating' in data and (data['rating'] < 1.0 or data['rating'] > 5.0):
            raise serializers.ValidationError({"rating": "Rating must be between 1.0 and 5.0."})

        return data

    def create(self, validated_data):
        rating = super().create(validated_data)
        rating.update_mechanic_rating()  # Update the mechanic's average rating
        return rating


    def update(self, instance, validated_data):
        rating = super().update(instance, validated_data)
        rating.update_mechanic_rating()  # Update the mechanic's average rating
        return rating
# ***** =====  END  ===== *****