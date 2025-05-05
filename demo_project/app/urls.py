"""
URL configuration for demo_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

# Django Imports
from django.urls import path

# Local Imports
from . import views

app_name = 'app'

urlpatterns = [
    # ? views.py URLS

    # * Authentication URLs =>
    
    path('', views.Home.as_view(), name='home'),  # Home view
    path('api/token/', views.MyTokenObtainPairView.as_view(), name='token_obtain_pair'),  # Token obtain view
    path('api/admin/register/', views.admin_registration, name='admin_registration'),  # Admin registration
    path('api/customer/register/', views.customer_registration, name='customer_registration'),  # Customer registration
    path('api/mechanic/register/', views.mechanic_registration, name='mechanic_registration'),  # Mechanic registration
    path('api/login/', views.login_via_email, name='login_via_email'),  # Login via email
    path('api/send-otp/login/', views.send_otp_for_sign_in_via_phone_number, name='send_otp_login'),  # Send OTP for login
    path('api/login/phone/', views.sign_in_via_phone_number, name='sign_in_via_phone'),  # Sign in via phone
    path('api/logout/', views.logout_user, name='logout_user'),  # Logout
    path('api/change-password/', views.change_password, name='change_password'),  # Change password
    path('api/request-password-reset/', views.request_password_reset, name='request_password_reset'),  # Request password reset
    path('api/password-reset/verify-otp/', views.verify_otp_for_reset_password, name='verify_otp_reset_password'),  # Verify OTP for reset
    path('api/reset-password/', views.reset_password_with_token, name='reset_password'),  # Reset password
    path('api/login/google/', views.sign_in_via_gmail, name='sign_in_via_gmail'),  # Sign in via Google
    path('api/user/profile/', views.get_user_profile, name='get_user_profile'),  # Get user profile
    path('api/user/profile/update/', views.update_user_profile, name='update_user_profile'),  # Update user profile
    path('api/contact-us/', views.contact_us, name='contact_us'),  # Contact Us
]