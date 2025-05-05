# Standard Library Imports
import os
from datetime import date, datetime, timedelta
import requests
from urllib.parse import urlparse

# Third-party Imports
from django.conf import settings
from django.contrib.auth import login, logout, authenticate
from django.core.files.base import ContentFile
from django.core.exceptions import ObjectDoesNotExist
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import transaction
from django.db.models import Count, F, Q
from django.db.models.functions import TruncDate
from django.db.utils import IntegrityError
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics, permissions, status
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.authentication import JWTAuthentication

# Local Imports
from .models import User, PasswordResetOTP, ContactUs
from .serializers import ( 
        MyTokenObtainPairSerializer, RegistrationSerializer,
        ChangePasswordSerializer, UserSerializer
    )
from .messages import (
        ADMIN_REGISTER_SUCCESS_MESSAGE, CUSTOMER_REGISTER_SUCCESS_MESSAGE, MECHANIC_REGISTER_SUCCESS_MESSAGE, 
        EMAIL_EXIST_MESSAGE, PHONE_NUMBER_EXIST_MESSAGE, REGISTER_SUCCESS_MESSAGE, 
        DEFAULT_ERROR_MESSAGE, INVALID_METHOD_MESSAGE, LOGIN_MESSAGE, USER_NOT_EXIST_MESSAGE,
        EMAIL_REQUIRED_MESSAGE, PHONE_OTP_MESSAGE, EMAIL_OTP_MESSAGE, INTERNAL_SERVER_ERROR_MESSAGE,
        PASSWORD_REQUIRED_MESSAGE
    )
from .utils import (
        format_serializer_errors, handle_validation_errors, handle_invalid_method, 
        handle_exception, handle_invalid_limit_offset, handle_error_response, 
        send_registration_email, send_2fa_sms, send_password_reset_otp, 
        send_confirmation_email, notify_admin_about_contact_request, generate_otp        
    )


# Create your views here.


# ***** View to Check API is running *****
# ! For Home Page
class Home(APIView):
    permission_classes = [permissions.AllowAny]
    def get(self, request):
        data = {
                'message': 'Platform is LIVE!!'
                }
        return JsonResponse(data)
# ***** =====  END  ===== ******


# ***** View related to TOKEN *****
# ! For Generating New TOKEN
class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]
# ***** =====  END  ===== ******


# ***** View related to Registration-via-email *****
# ! Register Admin
@api_view(['POST'])
@permission_classes([AllowAny])
def admin_registration(request):
    """
    Register a new admin user.
    Method: POST
    URL: /api/admin/register/
    """    
    if request.method != 'POST':
        # Handle invalid method error using the utility function
        return handle_invalid_method()

    # Validate the request data using the serializer
    serializer = RegistrationSerializer(data=request.data)
    if not serializer.is_valid():
        # Handling validation errors using the utility function
        return handle_validation_errors(serializer.errors)

    try:
        with transaction.atomic():
            validated_data = serializer.validated_data
            validated_data['user_type'] = 'admin'  # Force admin type

            password = validated_data.pop('password')
            email = validated_data.get('email').strip().lower()
            validated_data['email'] = email
            validated_data['username'] = email

            user = User.objects.create_user(email=email, password=password, **validated_data)

            refresh = RefreshToken.for_user(user)
            user_data = RegistrationSerializer(user).data

            return Response({
                'data': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'user': user_data,
                    'status': 'success',
                    'code': status.HTTP_201_CREATED
                },
                'message': ADMIN_REGISTER_SUCCESS_MESSAGE,
                'status': True
            }, status=status.HTTP_201_CREATED)
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! Register Customer
@api_view(['POST'])
@permission_classes([AllowAny])
def customer_registration(request):
    """
    Register a new customer user.
    Method: POST
    URL: /api/customer/register/
    """    
    if request.method != 'POST':
        # Handle invalid method error using the utility function
        return handle_invalid_method()
    
    # Validate the request data using the serializer
    serializer = RegistrationSerializer(data=request.data)

    if not serializer.is_valid():
        # Handling validation errors using the utility function
        return handle_validation_errors(serializer.errors)

    try:
        with transaction.atomic():
            validated_data = serializer.validated_data
            validated_data['user_type'] = 'customer'  # Force customer type

            password = validated_data.pop('password')
            email = validated_data.get('email').strip().lower()
            validated_data['email'] = email
            validated_data['username'] = email

            user = User.objects.create_user(email=email, password=password, **validated_data)

            refresh = RefreshToken.for_user(user)
            user_data = RegistrationSerializer(user).data

            return Response({
                'data': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'user': user_data,
                    'status': 'success',
                    'code': status.HTTP_201_CREATED
                },
                'message': CUSTOMER_REGISTER_SUCCESS_MESSAGE,
                'status': True
            }, status=status.HTTP_201_CREATED)
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! Register Mechanic
@api_view(['POST'])
@permission_classes([AllowAny])
def mechanic_registration(request):
    """
    Register a new mechanic user.
    Method: POST
    URL: /api/mechanic/register/
    """    
    if request.method != 'POST':
        # Handle invalid method error using the utility function
        return handle_invalid_method()

    serializer = RegistrationSerializer(data=request.data)

    if not serializer.is_valid():
        # Handling validation errors using the utility function
        return handle_validation_errors(serializer.errors)

    try:
        with transaction.atomic():
            validated_data = serializer.validated_data
            validated_data['user_type'] = 'mechanic'  # Force mechanic type

            password = validated_data.pop('password')
            email = validated_data.get('email').strip().lower()
            validated_data['email'] = email
            validated_data['username'] = email

            user = User.objects.create_user(email=email, password=password, **validated_data)

            refresh = RefreshToken.for_user(user)
            user_data = RegistrationSerializer(user).data

            return Response({
                'data': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'user': user_data,
                    'status': 'success',
                    'code': status.HTTP_201_CREATED
                },
                'message': MECHANIC_REGISTER_SUCCESS_MESSAGE,
                'status': True
            }, status=status.HTTP_201_CREATED)
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******


# ***** View related to Login, Two Factor Auth Verification, Logout *****
# ! For Signing In user
@api_view(['POST'])
@permission_classes([AllowAny])
def login_via_email(request):
    """
    Sign in user using email and password.
    Method: POST
    URL: /api/login/
    """
    try:
        if request.method == 'POST':
            email = request.data.get('email').strip().lower() 
            password = request.data.get('password')

            # Check if email is provided
            if not email:
                return handle_error_response(
                    details=EMAIL_REQUIRED_MESSAGE,
                    message=EMAIL_REQUIRED_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if password is provided
            if not password:
                return handle_error_response(
                    details=PASSWORD_REQUIRED_MESSAGE,
                    message=PASSWORD_REQUIRED_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            user = authenticate(request, email=email, password=password)

            if user:
                # * Issue JWT tokens
                refresh = RefreshToken.for_user(user)
                serializer = UserSerializer(user)  # Use this serializer for the user

                # * Issue a successful response with relevant data
                response_data = {
                    'data': {
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                        'user': {
                            **serializer.data,              # ! we can add custom data if required inside the user key
                        },
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': LOGIN_MESSAGE,
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # * User does not exist or password is incorrect
                return handle_error_response(
                    details=USER_NOT_EXIST_MESSAGE,
                    message=USER_NOT_EXIST_MESSAGE,
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! For sending OTP while Sign in via phone number
@api_view(['POST'])
@permission_classes([AllowAny])
def send_otp_for_sign_in_via_phone_number(request):
    """
    Send OTP for sign in via phone number.
    Method: POST
    URL: /api/send-otp/login/
    """
    try:
        # * For sending OTP via SMS
        # ? Use same for resend OTP
        if request.method == 'POST':
            country_code = request.data.get('country_code', None)
            phone_number = request.data.get('phone_number', None)

            if not country_code or not phone_number:
                # * Handle missing country code or phone number
                return handle_error_response(
                    details=DEFAULT_ERROR_MESSAGE,
                    message=DEFAULT_ERROR_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Find the user based on country code and phone number
            try:
                user = User.objects.get(country_code=country_code, 
                                        phone_number=phone_number, 
                                        is_active=True)
            except User.DoesNotExist:
                # * User does not exist
                return handle_error_response(
                    details=USER_NOT_EXIST_MESSAGE,
                    message=USER_NOT_EXIST_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check if the OTP was sent less than 2 minutes ago
            if user.verification_code and user.expiration_time > timezone.now():
                time_remaining = (user.expiration_time - timezone.now()).total_seconds()
                if time_remaining < 120:  # Less than 2 minutes
                    return handle_error_response(
                        details='An OTP has already been sent. Please wait for 2 minutes before requesting a new one.',
                        message='An OTP has already been sent. Please wait for 2 minutes before requesting a new one.',
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS
                    )

            # Generate verification code
            verification_code = generate_otp()
            # Set verification code and expiration time
            user.verification_code = verification_code
            user.expiration_time = timezone.now() + timedelta(minutes=10)
            user.save()

            # send_2fa_otp(user.email, verification_code)
            number = str(user.country_code) + str(user.phone_number)
            send_2fa_sms(number, verification_code)

            # Return a response indicating that the verification code has been sent
            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': PHONE_OTP_MESSAGE,
                'status': True
            }
            return Response(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! For Sign in via phone number
@api_view(['POST'])
@permission_classes([AllowAny])
def sign_in_via_phone_number(request):
    """
    Sign in user using phone number and OTP.
    Method: POST
    URL: /api/login/phone/
    """
    try:
        # * verify otp and return token 
        if request.method == 'POST':
            country_code = request.data.get('country_code', None)
            phone_number = request.data.get('phone_number', None)
            verification_code = request.data.get('verification_code')

            if not country_code or not phone_number or not verification_code:
                return handle_error_response(
                    details=DEFAULT_ERROR_MESSAGE,
                    message=DEFAULT_ERROR_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Find the user based on country code and phone number
            try:
                user = User.objects.get(country_code=country_code, phone_number=phone_number, is_active=True)
            except User.DoesNotExist:
                return handle_error_response(
                    details=USER_NOT_EXIST_MESSAGE,
                    message=USER_NOT_EXIST_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            if user.expiration_time and user.expiration_time < timezone.now():
                # Code has expired
                return handle_error_response(
                    details='Verification code has expired. Resend Code',
                    message='Verification code has expired. Resend Code',
                    status_code=status.HTTP_401_UNAUTHORIZED
                )

            if user.verification_code == verification_code and user.expiration_time > timezone.now():

                # Verification successful, proceed with login
                refresh = RefreshToken.for_user(user)
                serializer = UserSerializer(user)

                # * Issue a successful response with relevant data
                response_data = {
                    'data': {
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                        'user': {
                            **serializer.data,              # ! we can add custom data if required inside the user key
                        },
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': LOGIN_MESSAGE,
                    'status': True
                }

                # * Delete verification_code and expiration_time after successful verification
                user.verification_code = None
                user.expiration_time = None
                user.save()
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # * Verification failed, return an error
                return handle_error_response(
                    details='Invalid verification code.',
                    message='Invalid verification code.',
                    status_code=status.HTTP_401_UNAUTHORIZED
                )

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! For Logout user by blacklisting their TOKENS
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """
    Logout
    Method: POST
    URL: /api/logout/
    """
    try:
        # * Check if the request method is POST
        if request.method != 'POST':
            # Handle invalid method error using the utility function
            return handle_invalid_method()
        
        refresh_token = request.data.get("refresh_token")
        if not refresh_token:
            return Response({
                'data': {
                    'status': 'error',
                    'code': status.HTTP_400_BAD_REQUEST
                },
                'message': "Refresh token is required.",
                'status': False
            }, status=status.HTTP_400_BAD_REQUEST)

        token = RefreshToken(refresh_token)
        token.blacklist()

        response_data = {
            'data': {
                'status': 'success',
                'code': status.HTTP_200_OK
            },
            'message': "You have been successfully logged out!",
            'status': True
        }
        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******


# ***** View related to Password Change and Reset *****
# ! For Changing Password If the user remembers it
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """
    Change password for the authenticated user.
    Method: PUT
    URL: /api/change-password/
    """
    try:
        # * Check if the request method is PUT
        if request.method != 'PUT':
            # Handle invalid method error using the utility function
            return handle_invalid_method()

        user = request.user  # Get the authenticated user
        serializer = ChangePasswordSerializer(data=request.data)

        if serializer.is_valid():
            # Check old password
            if not user.check_password(serializer.validated_data.get("old_password")):
                response_data = {
                    'data': {
                        'status': 'error',
                        'code': status.HTTP_400_BAD_REQUEST
                    },
                    'message': "Wrong password.",
                    'status': False
                }
                return Response(response_data, status=status.HTTP_400_BAD_REQUEST)

            # Set the new password
            user.set_password(serializer.validated_data.get("new_password"))
            user.save()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK,
                },
                'message': 'Password updated successfully',
                'status': True
            }
            return Response(response_data, status=status.HTTP_200_OK)

        else:
            # Handling validation errors using the utility function
            return handle_validation_errors(serializer.errors)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ? These view are for password reset
# ! To generate password reset otp and send it into email => Required User email
@api_view(['POST'])
@permission_classes([AllowAny])
def request_password_reset(request):
    """
    Request a password reset by sending an OTP to the user's email.
    Method: POST
    URL: /api/request-password-reset/
    """
    try:
        # * Check if the request method is POST
        if request.method != 'POST':
            # Handle invalid method error using the utility function
            return handle_invalid_method()

        email = request.data.get('email').lower().strip()
        if not email:
            return handle_error_response(
                details=EMAIL_REQUIRED_MESSAGE,
                message=EMAIL_REQUIRED_MESSAGE,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Fetch the user by email, raise error if not found
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            # * User does not exist
            return handle_error_response(
                details=USER_NOT_EXIST_MESSAGE,
                message=USER_NOT_EXIST_MESSAGE,
                status_code=status.HTTP_404_NOT_FOUND
            )

        # Check if an OTP was sent in the last 2 minutes
        last_otp = PasswordResetOTP.objects.filter(user=user, is_valid=True).last()
        if last_otp and not last_otp.is_expired() and (timezone.now() - last_otp.created_at).total_seconds() < 120:
            # * OTP was sent less than 2 minutes ago
            # * Return an error response
            return handle_error_response(
                details='An OTP has already been sent. Please wait before requesting a new one.',
                message='An OTP has already been sent. Please wait before requesting a new one.',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS
            )

        otp = generate_otp()
        PasswordResetOTP.objects.create(user=user, otp=otp)

        # Send OTP via the new utility function
        send_password_reset_otp(user.email, otp)

        response_data = {
            'data': {
                'email': email,     # ! we can add custom data if required
                'status': 'success',
                'code': status.HTTP_200_OK
            },
            'message': 'OTP sent successfully',
            'status': True
        }
        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! To get access token for the reset token api => Required email and otp 
@api_view(['POST'])
@permission_classes([AllowAny])
def verify_otp_for_reset_password(request):
    """
    Verify the OTP for password reset.
    Method: POST
    URL: /api/password-reset/verify-otp/
    """
    try:
        # * Check if the request method is POST
        if request.method != 'POST':
            # Handle invalid method error using the utility function
            return handle_invalid_method()
        
        otp = request.data.get('otp')
        user_email = request.data.get('email').lower().strip()

        if not otp or not user_email:
            # * Handle missing OTP or email
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message="OTP and email are required.",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # * Fetch the user by email
        otp_instance = PasswordResetOTP.objects.filter(
            user__email=user_email, otp=otp, is_valid=True
        ).last()

        if not otp_instance:
            # * OTP does not exist or is invalid
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message="Invalid OTP.",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # * Check if the OTP is expired
        if otp_instance.is_expired():
            # * OTP has expired
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message="OTP has expired.",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # * Mark the OTP as verified
        otp_instance.is_verified = True
        otp_instance.save()

        # ! Delete all other OTP records for the user
        PasswordResetOTP.objects.filter(user=otp_instance.user).exclude(id=otp_instance.id).delete()

        # Return a simple success message
        response_data = {
            'data': {
                'status': 'success',
                'code': status.HTTP_200_OK
            },
            'message': "OTP verified successfully.",
            'status': True
        }
        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! To set new password => Required new_password and confirm_password
@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password_with_token(request):
    """
    Reset the password using the verified OTP.
    Method: POST
    URL: /api/reset-password/
    """
    try:
        # * Check if the request method is POST
        if request.method != 'POST':
            # Handle invalid method error using the utility function
            return handle_invalid_method()

        # Extract the email, new password, and confirm password from the request
        email = request.data.get('email').lower().strip()
        new_password = request.data.get('new_password')
        confirm_password = request.data.get('confirm_password')

        # Validate the input
        if not email or not new_password or not confirm_password:
            # * Handle missing email, new password, or confirm password
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message="Email, new password, and confirm password are required.",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            # * Passwords do not match
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message="Passwords do not match.",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        otp_instance = PasswordResetOTP.objects.filter(user__email=email, is_verified=True).first()

        if not otp_instance:
            return Response({
                'data': {
                    'status': 'error',
                    'code': status.HTTP_404_NOT_FOUND
                },
                'message': 'No verified OTP found for this email.',
                'status': False
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Update the user's password
        user = otp_instance.user
        user.set_password(new_password)
        user.save()

        # Issue JWT tokens
        refresh = RefreshToken.for_user(user)

        # Delete the OTP entry after successful password reset
        otp_instance.hard_delete()

        serializer = UserSerializer(user)

        return Response({
            'data': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': {
                    **serializer.data,              # ! we can add custom data if required inside the user key
                },
                'status': 'success',
                'code': status.HTTP_200_OK
            },
            'message': 'Password reset successfully.',
            'status': True
        }, status=status.HTTP_200_OK)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******


# ***** Sign IN / Register via GMAIL *****
@api_view(['POST'])
@permission_classes([AllowAny])
def sign_in_via_gmail(request):
    """
    Sign in user using Google OAuth2.
    Method: POST
    URL: /api/login/google/
    """
    try:
        # * Check if the request method is POST
        if request.method != 'POST':
            # Handle invalid method error using the utility function
            return handle_invalid_method()

        access_token = request.data.get('access_token')
        user_type = request.data.get('user_type', 'customer')  # ? CHOICES = "customer" / "mechanic" / "admin"
        
        # * Using Google API to verify the access token
        user_info_url = 'https://www.googleapis.com/oauth2/v1/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        user_info_response = requests.get(user_info_url, headers=headers)

        if user_info_response.status_code != 200:
            # * Failed to obtain user info
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message='Failed to obtain user info',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        user_info = user_info_response.json()

        # Example: Assuming email is used for login
        email = user_info.get('email')
        if not email:
            # * Email not found in user info
            # * Return an error response
            return handle_error_response(
                details=DEFAULT_ERROR_MESSAGE,
                message='Email not found in user info',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Extract additional user information
        given_name = user_info.get('given_name', '')
        family_name = user_info.get('family_name', '')
        profile_picture_url = user_info.get('picture')  # Extract profile picture URL

        # Find or create user based on email
        user, created = User.objects.get_or_create(email=email)

        if created:
            user.username = email  # Set username for new user
            user.first_name = given_name
            user.last_name = family_name
            user.user_type=user_type    # ! Adding the Account Type Here
            
            # Save profile picture only for new users
            if profile_picture_url:
                profile_picture_filename = os.path.basename(urlparse(profile_picture_url).path)
                image_response = requests.get(profile_picture_url)
                if image_response.status_code == 200:
                    user.profile_picture.save(profile_picture_filename, ContentFile(image_response.content), save=False)
            user.save()
            message = "User  registered successfully."  # Sign-up message
        else:
            message = "User  logged in successfully."  # Sign-in message

        # * Issue JWT tokens
        refresh = RefreshToken.for_user(user)
        serializer = UserSerializer(user)  # Use this serializer for the user
        
        # * Issue a successful response with relevant data
        response_data = {
            'data': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': {
                    **serializer.data,              # ! we can add custom data if required inside the user key
                },
                'status': 'success',       
                'code': status.HTTP_200_OK
            },
            'message': message,
            'status': True
        }
        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******


# ***** Views for  User Profile Management *****
# ! View User Profile
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    """
    Get the profile of the authenticated user.
    Method: GET
    URL: /api/user/profile/
    """
    user = request.user
    try:
        serializer = UserSerializer(user)

        # * New response format
        response_data = {
            'data': {
                'user': {
                    **serializer.data,              # ! we can add custom data if required inside the user key
                },
                'status': 'success',  
                'code': status.HTTP_200_OK
            },
            'message': 'User Profile Data.',
            'status': True
        }
        # * Return the response data
        return JsonResponse(response_data, status=status.HTTP_200_OK)
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! Update User Profile
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_user_profile(request):
    """
    Update the profile of the authenticated user.
    Method: PATCH
    URL: /api/user/profile/update/
    """
    
    try:
        # * Check if the request method is PATCH
        if request.method != 'PATCH':
            # Handle invalid method error using the utility function
            return handle_invalid_method()
        
        user = request.user
        data = request.data

        # * Check for email uniqueness only if it is provided in the request data
        if 'email' in data:
            new_email = data['email'].strip().lower()
            if User.objects.filter(email=new_email).exclude(id=user.id).exists():
                # * Email already exists
                # * Return an error response
                return handle_error_response(
                    details=EMAIL_EXIST_MESSAGE,
                    message=EMAIL_EXIST_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )

        # * Check for phone number and country code uniqueness only if both are provided in the request data
        if 'phone_number' in data and 'country_code' in data:
            new_phone_number = data['phone_number']
            new_country_code = data['country_code']
            if User.objects.filter(phone_number=new_phone_number, country_code=new_country_code).exclude(id=user.id).exists():
                # * Phone number already exists
                # * Return an error response
                return handle_error_response(
                    details=PHONE_NUMBER_EXIST_MESSAGE,
                    message=PHONE_NUMBER_EXIST_MESSAGE,
                    status_code=status.HTTP_400_BAD_REQUEST
                )

        serializer = UserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            with transaction.atomic():
                serializer.save(is_active=True)

                # * New response format
                response_data = {
                    'data': {
                        'user': {
                            **serializer.data,              # ! we can add custom data if required inside the user key
                        },
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'User Profile Updated Successfully.',
                    'status': True
                }
                return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handling validation errors using the utility function
            return handle_validation_errors(serializer.errors)
        
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******


# ***** Views for Contact Us *****
@api_view(['POST'])
@permission_classes([AllowAny])
def contact_us(request):
    """
    Contact Us API
    Method: POST
    URL: /api/contact-us/
    """
    try:
        # * Check if the request method is POST
        if request.method == 'POST':
            # * Parse the request data
            data = request.data

            # * Create a new ContactUs instance
            contact_us_instance = ContactUs(
                name=data.get('name'),
                email=data.get('email'),
                phone_number=data.get('phone_number'),
                message=data.get('message')
            )

            # * Save the instance to the database
            contact_us_instance.save()

            # * Send confirmation email to the user
            send_confirmation_email(contact_us_instance)
            
            # * Notify admin about the new contact request
            notify_admin_about_contact_request(contact_us_instance)

            # * Return a success response
            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_201_CREATED
                },
                'message': 'Thank You for Contacting Us.',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_201_CREATED)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******