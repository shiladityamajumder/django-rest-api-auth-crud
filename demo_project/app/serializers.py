# Django Imports
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

# Third-party Imports
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

# Local Imports
# * Models
from .models import User, PasswordResetOTP


# ********** Authentication and User Table related serializers **********
# ! For Generating New TOKEN
# ? REF: https://medium.com/django-rest/django-rest-framework-jwt-authentication-94bee36f2af8
class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    
    def validate(self, attrs):
        email = attrs.get("email", None)
        password = attrs.get("password", None)
        if email is None or password is None:
            raise serializers.ValidationError(
                "Both email and password are required to log in."
            )

        user = authenticate(username=email, password=password)

        if user is None:
            raise serializers.ValidationError(
                "No user with the given email and password found."
            )
        
        if not user.is_active:
            raise serializers.ValidationError(
                "User account is disabled."
            )

        refresh = self.get_token(user)

        return {
            "email": email,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }


# ! Serializer For User Model for Registration
class RegistrationSerializer(serializers.ModelSerializer):
    confirm_password = serializers.CharField(write_only=True)
    full_name = serializers.SerializerMethodField()
    
    phone_number = serializers.CharField(required=False, allow_blank=True, max_length=16)
    device_token = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    user_type = serializers.ChoiceField(choices=User.USER_TYPE_CHOICES, default='customer')
    
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'password', 'confirm_password', 'first_name', 'last_name', 'full_name',
            'country_code', 'phone_number', 'profile_picture', 'bio', 'date_of_birth', 'address', 
            'postal_code', 'state', 'country', 'city', 'latitude', 'longitude', 'device_token', 
            'is_voice_alert', 'is_push_notification', 'dark_mode', 'referral_code', 'is_verified', 
            'is_active', 'user_type',

            # Mechanic Fields
            'mechanic_license_number', 'years_of_experience', 'specialization', 'is_available',
            'average_rating', 'total_ratings', 'hourly_rate', 'service_radius', 'is_certified',
            'certification_details',

            # Customer Fields
            'emergency_contact_name', 'emergency_contact_number',
        ]
        extra_kwargs = {
            'password': {'write_only': True},
            'id': {'read_only': True},
            'referral_code': {'read_only': True},
            'is_verified': {'read_only': True},
            'is_active': {'read_only': True},
        }

    def validate(self, data):
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        email = data.get('email')
        if email:
            data['email'] = email.strip().lower()
        phone = data.get('phone_number')
        code = data.get('country_code')

        if not all([password, confirm_password, email]):
            raise serializers.ValidationError({"required_fields": "Email, password, and confirm password are required"})

        if password != confirm_password:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match"})

        # Validate password strength
        try:
            validate_password(password)
        except ValidationError as e:
            raise serializers.ValidationError({'password': e.messages})

        # Check for unique email using static method
        if User.is_email_registered(email):
            raise serializers.ValidationError({"email": "Email is already registered"})

        # Check for unique phone number using static method
        if phone and code and User.is_phone_registered(phone, code):
            raise serializers.ValidationError({"phone_number": "Phone number already registered with this country code"})

        data['email'] = email.strip().lower()  # Normalize email
        return data
    
    def create(self, validated_data):
        password = validated_data.pop('password', None)
        validated_data.pop('confirm_password', None)
        email = validated_data.pop('email')
        validated_data['username'] = email.strip().lower()

        user = User(**validated_data)
        user.email = email.strip().lower()
        user.set_password(password)

        # Generate and set referral code
        user.referral_code = user.generate_referral_code()
        user.save()
        return user

    def get_full_name(self, obj):
        return obj.get_full_name()


# ! To Change Password if the user remember his password
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    confirm_password = serializers.CharField(required=True)

    def validate(self, data):
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        if new_password != confirm_password:
            raise serializers.ValidationError("The new passwords do not match.")

        # Validate password strength
        try:
            validate_password(new_password)
        except ValidationError as e:
            raise serializers.ValidationError(str(e))

        return data


# ! Serializer for User Profile and all-user related data
class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    user_type = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'full_name', 'first_name', 'last_name', 'email', 'country_code', 'phone_number', 
            'profile_picture', 'bio', 'date_of_birth', 'address', 'postal_code', 'state', 'country', 
            'city', 'latitude', 'longitude', 'device_token', 'is_voice_alert', 'is_push_notification', 
            'dark_mode', 'referral_code', 'is_verified', 'is_active', 'user_type', 
            'mechan ic_license_number', 'years_of_experience', 'specialization', 'is_available', 
            'average_rating', 'total_ratings', 'hourly_rate', 'service_radius', 
            'is_certified', 'certification_details', 'emergency_contact_name', 
            'emergency_contact_number'
        ]
        read_only_fields = ['id', 'is_active', 'user_type']

    def get_full_name(self, obj):
        return obj.get_full_name() if obj.get_full_name() else None
# ***** =====  END  ===== *****