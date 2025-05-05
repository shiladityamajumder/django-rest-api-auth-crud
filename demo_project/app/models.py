# Standard Library Imports
import uuid
import random
import string

# Django Imports
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext as _
from django.conf import settings


# Create your models here.


# ***** =====  Tables for User Related Data  ===== *****
# ! User Manager
class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email is required.'))
        
        email = self.normalize_email(email)
        extra_fields.setdefault('username', email)
        user = self.model(email=email.strip().lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('user_type', 'admin')

        if not extra_fields.get('is_staff'):
            raise ValueError(_('Superuser must have is_staff=True.'))
        if not extra_fields.get('is_superuser'):
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)


# ! User Table
class User(AbstractUser):
    # -------------------------------
    # Choices
    # -------------------------------
    USER_TYPE_CHOICES = [
        ('customer', 'Customer (Car Owner)'),
        ('mechanic', 'Mechanic'),
        ('admin', 'Platform Admin'),
    ]

    # -------------------------------
    # Primary Identification
    # -------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_('email address'), unique=True)
    country_code = models.CharField(max_length=8, default="+91")
    phone_number = models.CharField(max_length=16, unique=True, null=True, blank=True)

    # -------------------------------
    # User Type and Profile
    # -------------------------------
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='customer')
    profile_picture = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    bio = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    
    # -------------------------------
    # Address & Location
    # -------------------------------
    address = models.TextField(blank=True)
    city = models.CharField(max_length=32, blank=True)
    state = models.CharField(max_length=16, blank=True)
    country = models.CharField(max_length=32, blank=True)    
    postal_code = models.CharField(max_length=8, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # -------------------------------
    # Mechanic-specific Fields
    # -------------------------------
    mechanic_license_number = models.CharField(max_length=50, blank=True, null=True)  # For mechanics
    years_of_experience = models.PositiveIntegerField(blank=True, null=True)  # For mechanics
    specialization = models.CharField(max_length=100, blank=True, null=True)  # For mechanics
    is_available = models.BooleanField(default=True)  # For mechanics
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)  # For mechanics
    total_ratings = models.PositiveIntegerField(default=0)  # For mechanics
    hourly_rate = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)  # For mechanics
    service_radius = models.PositiveIntegerField(null=True, blank=True)  # For mechanics (in kilometers)
    is_certified = models.BooleanField(default=False)  # For mechanics
    certification_details = models.TextField(blank=True, null=True)  # For mechanics

    # -------------------------------
    # Customer-specific Fields
    # -------------------------------    
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)  # For customers
    emergency_contact_number = models.CharField(max_length=16, blank=True, null=True)  # For customers
    
    # -------------------------------
    # Settings
    # -------------------------------
    device_token = models.CharField(max_length=255, null=True, blank=True)  # To store the device token    
    is_voice_alert = models.BooleanField(default=False)
    is_push_notification = models.BooleanField(default=True)
    dark_mode = models.BooleanField(default=False)

    # -------------------------------
    # Audit Fields
    # -------------------------------
    date_joined = models.DateTimeField(auto_now_add=True, verbose_name=_('Date Joined'))
    referral_code = models.CharField(max_length=10, unique=True, blank=True)

    # -------------------------------
    # OTP Verification (Phone Login)
    # -------------------------------
    verification_code = models.CharField(max_length=6, null=True, blank=True)  # Assuming a 6-digit code
    expiration_time = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)

    # -------------------------------
    # Django Auth Settings
    # -------------------------------
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username'] # removes email from REQUIRED_FIELDS

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        indexes = [
            models.Index(fields=['phone_number', 'country_code']),  # Optimized for faster lookups on phone numbers and country codes
        ]

    # -------------------------------
    # Instance Methods
    # -------------------------------
    def __str__(self):
        return self.email

    # * To prevent duplicate phone number with same country code 
    def save(self, *args, **kwargs):
        # Generate referral code if it's a new user
        if not self.referral_code:
            self.referral_code = self.generate_referral_code()
        
        # Check if the phone_number is unique for the given country_code
        if self.phone_number and self.country_code:
            existing_users_with_same_phone = User.objects.filter(
                phone_number=self.phone_number,
                country_code=self.country_code
            ).exclude(id=self.id)

            if existing_users_with_same_phone.exists():
                raise ValidationError(_('A user with this phone number and country code already exists.'))

        super().save(*args, **kwargs)

    def generate_referral_code(self):
        """Generate a unique referral code."""
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        while User.objects.filter(referral_code=code).exists():
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return code
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def is_mechanic(self):
        return self.user_type == 'mechanic'

    def is_customer(self):
        return self.user_type == 'customer'

    def is_admin(self):
        return self.user_type == 'admin'

    def update_rating(self, new_rating):
        """Update the average rating and total ratings for the mechanic."""
        if self.user_type != 'mechanic':
            raise ValidationError(_('Only mechanics can have ratings updated.'))
        self.total_ratings += 1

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
    def is_email_registered(email):
        return User.objects.filter(email=email.strip().lower()).exists()

    @staticmethod
    def is_phone_registered(phone_number, country_code):
        return User.objects.filter(phone_number=phone_number, country_code=country_code).exists()

    @classmethod
    def create_admin(cls, validated_data):
        user_data = {
            'email': validated_data['email'].strip().lower(),
            'username': validated_data['email'].strip().lower(),
            'password': validated_data['password'],
            'first_name': validated_data.get('first_name'),
            'last_name': validated_data.get('last_name'),
            'user_type': 'admin',
            'phone_number': validated_data.get('phone_number'),
            'country_code': validated_data.get('country_code'),
        }

        # Remove None values
        user_data = {k: v for k, v in user_data.items() if v is not None}

        user = cls.objects.create_user(**user_data)
        return user
    
    @classmethod
    def create_mechanic(cls, validated_data):
        user_data = {
            'email': validated_data['email'].strip().lower(),
            'username': validated_data['email'].strip().lower(),
            'password': validated_data['password'],
            'first_name': validated_data.get('first_name'),
            'last_name': validated_data.get('last_name'),
            'user_type': 'mechanic',
            'phone_number': validated_data.get('phone_number'),
            'country_code': validated_data.get('country_code'),
        }

        # Remove None values
        user_data = {k: v for k, v in user_data.items() if v is not None}

        user = cls.objects.create_user(**user_data)
        return user
    
    @classmethod
    def create_customer(cls, validated_data):
        user_data = {
            'email': validated_data['email'].strip().lower(),
            'username': validated_data['email'].strip().lower(),
            'password': validated_data['password'],
            'first_name': validated_data.get('first_name'),
            'last_name': validated_data.get('last_name'),
            'user_type': 'customer',
            'phone_number': validated_data.get('phone_number'),
            'country_code': validated_data.get('country_code'),
        }

        # Remove None values
        user_data = {k: v for k, v in user_data.items() if v is not None}

        user = cls.objects.create_user(**user_data)
        return user
# ***** =====  END  ===== *****


# ***** =====  Tables for assword Reset OTP ===== *****
# ! Password Reset Table 
class PasswordResetOTP(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='password_reset_otps')
    otp = models.CharField(max_length=6)
    is_valid = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)

    # Meta information
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Created At'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Updated At'))
    is_active = models.BooleanField(default=True, verbose_name=_('Is Active'))

    def __str__(self):
        return f"Password Reset OTP for {self.user.email}"

    def is_expired(self):
        """OTP is valid for 10 minutes"""
        if self.created_at is None:
            return True  # If created_at is None, consider the OTP expired
        expiry_time = self.created_at + timezone.timedelta(minutes=10)
        return timezone.now() > expiry_time

    def clean(self):
        """Prevent generating multiple OTPs for the same user within a short period"""
        last_otp = PasswordResetOTP.objects.filter(user=self.user, is_valid=True).last()
        if last_otp and not last_otp.is_expired():
            raise ValidationError("An OTP has already been sent. Please wait before requesting a new one.")

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
# ***** =====  END  ===== *****


# ! Contact Us Table 
# ***** =====  Tables for Contact Us Data  ===== *****
class ContactUs(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone_number = models.CharField(max_length=16, blank=True)
    message = models.TextField()

    # Default fields
    created_at = models.DateTimeField(auto_now_add=True)
    last_modified_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # add is_active field

    class Meta:
        verbose_name = "Contact Us"
        verbose_name_plural = "Contact Us Entries"
        ordering = ['-created_at']  # Order by created_at descending

    def __str__(self):
        return f"Contact Us from {self.name} ({self.email}) on {self.created_at}"

    def save(self, *args, **kwargs):
        # You can add any additional logic here if needed
        super().save(*args, **kwargs)

    # * For soft delete
    def soft_delete(self, *args, **kwargs):
        self.is_active = False  # set is_active field to False
        self.save()
    
    # * For Hard delete
    def hard_delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
# ***** =====  END  ===== *****