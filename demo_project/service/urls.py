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

app_name = 'service'

urlpatterns = [
    # ? views.py URLS
    
    # Service Type URLs
    path('api/service-type/add/', views.add_service_type, name='add_service_type'),  # Add a new service type
    path('api/service-type/edit/<int:service_type_id>/', views.edit_service_type, name='edit_service_type'),  # Edit an existing service type
    path('api/service-type/view/', views.view_service_type, name='view_service_type'),  # View service types
    path('api/service-type/view/<int:service_type_id>/', views.view_service_type, name='view_specific_service_type'),  # View a specific service type
    path('api/service-type/delete/<int:service_type_id>/', views.delete_service_type, name='delete_service_type'),  # Delete a service type

    # Part URLs
    path('api/part/add/', views.add_part, name='add_part'),  # Add a new part
    path('api/part/edit/<int:part_id>/', views.edit_part, name='edit_part'),  # Edit an existing part
    path('api/part/view/', views.view_parts, name='view_parts'),  # View parts
    path('api/part/view/<int:part_id>/', views.view_parts, name='view_specific_part'),  # View a specific part
    path('api/part/delete/<int:part_id>/', views.delete_part, name='delete_part'),  # Delete a part

    # Vehicle URLs
    path('api/vehicle/add/', views.add_vehicle, name='add_vehicle'),  # Add a new vehicle
    path('api/vehicle/edit/<int:vehicle_id>/', views.edit_vehicle, name='edit_vehicle'),  # Edit an existing vehicle
    path('api/vehicle/view/', views.view_vehicle, name='view_vehicle'),  # View vehicles
    path('api/vehicle/view/<int:vehicle_id>/', views.view_vehicle, name='view_specific_vehicle'),  # View a specific vehicle
    path('api/vehicle/delete/<int:vehicle_id>/', views.delete_vehicle, name='delete_vehicle'),  # Delete a vehicle

    # Booking URLs
    path('api/booking/add/', views.add_booking, name='add_booking'),  # Add a new booking
    path('api/booking/edit/<int:booking_id>/', views.edit_booking, name='edit_booking'),  # Edit an existing booking
    path('api/booking/view/', views.view_booking, name='view_booking'),  # View bookings
    path('api/booking/view/<int:booking_id>/', views.view_booking, name='view_specific_booking'),  # View a specific booking
    path('api/booking/delete/<int:booking_id>/', views.delete_booking, name='delete_booking'),  # Delete a booking

    # Review URLs
    path('api/review/add/', views.add_review, name='add_review'),  # Add a new review
    path('api/review/edit/<int:review_id>/', views.edit_review, name='edit_review'),  # Edit an existing review
    path('api/review/view/', views.view_review, name='view_review'),  # View reviews
    path('api/review/view/<int:review_id>/', views.view_review, name='view_specific_review'),  # View a specific review
    path('api/review/delete/<int:review_id>/', views.delete_review, name='delete_review'),  # Delete a review

    # Rating URLs
    path('api/rating/add/', views.add_rating, name='add_rating'),  # Add a new rating
    path('api/rating/edit/<int:rating_id>/', views.edit_rating, name='edit_rating'),  # Edit an existing rating
    path('api/rating /view/', views.view_rating, name='view_rating'),  # View ratings
    path('api/rating/view/<int:rating_id>/', views.view_rating, name='view_specific_rating'),  # View a specific rating
    path('api/rating/delete/<int:rating_id>/', views.delete_rating, name='delete_rating'),  # Delete a rating    
]