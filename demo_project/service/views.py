# Standard Library Imports
import os
from datetime import date, datetime, timedelta
import requests
from urllib.parse import urlparse

# Third-party Imports
from django.conf import settings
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


# Local Imports
from .models import (
        ServiceType, Part, Vehicle, 
        Booking, Review, MechanicRating
    )
from .serializers import ( 
        ServiceTypeSerializer, PartSerializer, VehicleSerializer,
        BookingSerializer, ReviewSerializer, MechanicRatingSerializer
    )
from .utils import (
        fetch_paginated_service_types, fetch_paginated_parts,
        fetch_paginated_vehicles, fetch_paginated_bookings,
        fetch_paginated_reviews, fetch_paginated_ratings
    )
from app.utils import (
        format_serializer_errors, handle_validation_errors, handle_invalid_method, 
        handle_exception, handle_invalid_limit_offset, handle_error_response, 
        send_registration_email, send_2fa_sms, send_password_reset_otp, 
        send_confirmation_email, notify_admin_about_contact_request, generate_otp
    )
from app.permissions import (
        IsCustomer, IsMechanic, IsAdminUser
    )
from app.messages import (
        ADMIN_REGISTER_SUCCESS_MESSAGE, CUSTOMER_REGISTER_SUCCESS_MESSAGE, MECHANIC_REGISTER_SUCCESS_MESSAGE, 
        EMAIL_EXIST_MESSAGE, PHONE_NUMBER_EXIST_MESSAGE, REGISTER_SUCCESS_MESSAGE, 
        DEFAULT_ERROR_MESSAGE, INVALID_METHOD_MESSAGE, LOGIN_MESSAGE, USER_NOT_EXIST_MESSAGE,
        EMAIL_REQUIRED_MESSAGE, PHONE_OTP_MESSAGE, EMAIL_OTP_MESSAGE, INTERNAL_SERVER_ERROR_MESSAGE,
        SERVICE_TYPE_NOT_FOUND_MESSAGE, PART_NOT_FOUND_MESSAGE, VEHICLE_NOT_FOUND_MESSAGE,
        BOOKING_NOT_FOUND_MESSAGE, REVIEW_NOT_FOUND_MESSAGE, RATING_NOT_FOUND_MESSAGE, 
        MECHANIC_NOT_FOUND_MESSAGE,
    )


# Create your views here.


# ***** CRUD API for ServiceType model *****
# ! API to add a new service type
# ! Can only be accessed by admin users
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def add_service_type(request):
    """
    Add a new service type.
    Method: POST
    URL: /api/service-type/add/
    """    
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = ServiceTypeSerializer(data=request.data)

            # Validate and save the service type
            if serializer.is_valid():
                serializer.save(is_active=True)  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'service_type': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Service type added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing service type
# ! Can only be accessed by admin users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def edit_service_type(request, service_type_id):
    """
    Edit an existing service type.
    Method: PATCH
    URL: /api/service-type/edit/<service_type_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the service type by ID
            try:
                service_type = ServiceType.objects.get(id=service_type_id)
            except ServiceType.DoesNotExist:
                return handle_error_response(
                    details=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                    message=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = ServiceTypeSerializer(service_type, data=request.data, partial=True)

            # Validate and save the updated service type
            if serializer.is_valid():
                serializer.save(is_active=True)
                response_data = {
                    'data': {
                        'service_type': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Service type updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all service types
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_service_type(request, service_type_id=None):
    """
    View service types or a specific service type.
    Method: GET, POST
    URL: /api/service-type/view/ or /api/service-type/view/<service_type_id>/
    """    
    try:
        if request.method == 'GET':
            if service_type_id:
                try:
                    service_type = ServiceType.objects.get(id=service_type_id, is_active=True)
                except ServiceType.DoesNotExist:
                    return handle_error_response(
                        details=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                        message=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = ServiceTypeSerializer(service_type)
                response_data = {
                    'data': {
                        'service_type': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Service type fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all service types without pagination
                service_types = ServiceType.objects.filter(is_active=True)
                serializer = ServiceTypeSerializer(service_types, many=True)
                response_data = {
                    'data': {
                        'service_types': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Service types fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for service types
            return fetch_paginated_service_types(request)

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view a specific service type
# ! Can be accessed by all users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_service_type(request, service_type_id):
    """
    Delete a service type.
    Method: DELETE
    URL: /api/service-type/delete/<service_type_id>/
    """    
    try:
        if request.method == 'DELETE':
            # Try to get the service type by ID
            try:
                service_type = ServiceType.objects.get(id=service_type_id, is_active=True)
            except ServiceType.DoesNotExist:
                return handle_error_response(
                    details=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                    message=SERVICE_TYPE_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the service type
            service_type.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Service type deleted successfully',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== ******
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================
# ***** CRUD API for Part model *****
# ! API to add a new part
# ! Can only be accessed by admin users
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def add_part(request):
    """
    Add a new part.
    Method: POST
    URL: /api/part/add/
    """    
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = PartSerializer(data=request.data)

            # Validate and save the part
            if serializer.is_valid():
                serializer.save()  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'part': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Part added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing part
# ! Can only be accessed by admin users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def edit_part(request, part_id):
    """
    Edit an existing part.
    Method: PATCH
    URL: /api/part/edit/<part_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the part by ID
            try:
                part = Part.objects.get(id=part_id, is_active=True)
            except Part.DoesNotExist:
                return handle_error_response(
                    details=PART_NOT_FOUND_MESSAGE,
                    message=PART_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = PartSerializer(part, data=request.data, partial=True)

            # Validate and save the updated part
            if serializer.is_valid():
                serializer.save()
                response_data = {
                    'data': {
                        'part': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Part updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all parts or a specific part
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_parts(request, part_id=None):
    """
    View parts or a specific part.
    Method: GET, POST
    URL: /api/part/view/ or /api/part/view/<part_id>/
    """    
    try:
        if request.method == 'GET':
            if part_id:
                # View a specific part
                try:
                    part = Part.objects.get(id=part_id, is_active=True)
                except Part.DoesNotExist:
                    return handle_error_response(
                        details=PART_NOT_FOUND_MESSAGE,
                        message=PART_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )

                serializer = PartSerializer(part)
                response_data = {
                    'data': {
                        'part': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Part fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all parts without pagination
                parts = Part.objects.filter(is_active=True)
                serializer = PartSerializer(parts, many=True)
                response_data = {
                    'data': {
                        'parts': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Parts fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for parts
            return fetch_paginated_parts(request)

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to delete a part
# ! Can only be accessed by admin users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_part(request, part_id):
    """
    Delete a part.
    Method: DELETE
    URL: /api/part/delete/<part_id>/
    """    
    try:
        if request.method == 'DELETE':
            # Try to get the part by ID
            try:
                part = Part.objects.get(id=part_id, is_active=True)
            except Part.DoesNotExist:
                return handle_error_response(
                    details=PART_NOT_FOUND_MESSAGE,
                    message=PART_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the part
            part.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Part deleted successfully',
                'status': True
            }
            return Response(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== *****
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================
# ***** CRUD API for Vehicle model *****
# ! API to add a new vehicle
# ! Can only be accessed by authenticated users
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_vehicle(request):
    """
    Add a new vehicle.
    Method: POST
    URL: /api/vehicle/add/
    """    
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = VehicleSerializer(data=request.data)

            # Validate and save the vehicle
            if serializer.is_valid():
                serializer.save(is_active=True)  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'vehicle': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Vehicle added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing vehicle
# ! Can only be accessed by authenticated users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_vehicle(request, vehicle_id):
    """
    Edit an existing vehicle.
    Method: PATCH
    URL: /api/vehicle/edit/<vehicle_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the vehicle by ID
            try:
                vehicle = Vehicle.objects.get(id=vehicle_id)
            except Vehicle.DoesNotExist:
                return handle_error_response(
                    details=VEHICLE_NOT_FOUND_MESSAGE,
                    message=VEHICLE_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = VehicleSerializer(vehicle, data=request.data, partial=True)

            # Validate and save the updated vehicle
            if serializer.is_valid():
                serializer.save(is_active=True)
                response_data = {
                    'data': {
                        'vehicle': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Vehicle updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()
        
    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all vehicles or a specific vehicle
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_vehicle(request, vehicle_id=None):
    """
    View vehicles or a specific vehicle.
    Method: GET, POST
    URL: /api/vehicle/view/ or /api/vehicle/view/<vehicle_id>/
    """    
    try:
        if request.method == 'GET':
            if vehicle_id:
                try:
                    vehicle = Vehicle.objects.get(id=vehicle_id, is_active=True)
                except Vehicle.DoesNotExist:
                    return handle_error_response(
                        details=VEHICLE_NOT_FOUND_MESSAGE,
                        message=VEHICLE_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = VehicleSerializer(vehicle)
                response_data = {
                    'data': {
                        'vehicle': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Vehicle fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all vehicles without pagination
                vehicles = Vehicle.objects.filter(is_active=True)
                serializer = VehicleSerializer(vehicles, many=True)
                response_data = {
                    'data': {
                        'vehicles': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Vehicles fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for vehicles
            return fetch_paginated_vehicles(request)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to delete a specific vehicle
# ! Can only be accessed by authenticated users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_vehicle(request, vehicle_id):
    """
    Delete a vehicle.
    Method: DELETE
    URL: /api/vehicle/delete/<vehicle_id>/
    """
    try:
        if request.method == 'DELETE':
            # Try to get the vehicle by ID
            try:
                vehicle = Vehicle.objects.get(id=vehicle_id, is_active=True)
            except Vehicle.DoesNotExist:
                return handle_error_response(
                    details=VEHICLE_NOT_FOUND_MESSAGE,
                    message=VEHICLE_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the vehicle
            vehicle.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Vehicle deleted successfully',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== *****
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================
# ***** CRUD API for Booking model *****
# ! API to add a new booking
# ! Can only be accessed by authenticated users
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_booking(request):
    """
    Add a new booking.
    Method: POST
    URL: /api/booking/add/
    """    
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = BookingSerializer(data=request.data)

            # Validate and save the booking
            if serializer.is_valid():
                serializer.save(is_active=True)  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'booking': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Booking added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing booking
# ! Can only be accessed by authenticated users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_booking(request, booking_id):
    """
    Edit an existing booking.
    Method: PATCH
    URL: /api/booking/edit/<booking_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the booking by ID
            try:
                booking = Booking.objects.get(id=booking_id)
            except Booking.DoesNotExist:
                return handle_error_response(
                    details=BOOKING_NOT_FOUND_MESSAGE,
                    message=BOOKING_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = BookingSerializer(booking, data=request.data, partial=True)

            # Validate and save the updated booking
            if serializer.is_valid():
                serializer.save(is_active=True)
                response_data = {
                    'data': {
                        'booking': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Booking updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all bookings or a specific booking
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_booking(request, booking_id=None):
    """
    View bookings or a specific booking.
    Method: GET, POST
    URL: /api/booking/view/ or /api/booking/view/<booking_id>/
    """    
    try:
        if request.method == 'GET':
            if booking_id:
                try:
                    booking = Booking.objects.get(id=booking_id, is_active=True)
                except Booking.DoesNotExist:
                    return handle_error_response(
                        details=BOOKING_NOT_FOUND_MESSAGE,
                        message=BOOKING_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = BookingSerializer(booking)
                response_data = {
                    'data': {
                        'booking': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Booking fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all bookings without pagination
                bookings = Booking.objects.filter(is_active=True)
                serializer = BookingSerializer(bookings, many=True)
                response_data = {
                    'data': {
                        'bookings': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Bookings fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for bookings
            return fetch_paginated_bookings(request)

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to delete a specific booking
# ! Can only be accessed by authenticated users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_booking(request, booking_id):
    """
    Delete a booking.
    Method: DELETE
    URL: /api/booking/delete/<booking_id>/
    """    
    try:
        if request.method == 'DELETE':
            # Try to get the booking by ID
            try:
                booking = Booking.objects.get(id=booking_id, is_active=True)
            except Booking.DoesNotExist:
                return handle_error_response(
                    details=BOOKING_NOT_FOUND_MESSAGE,
                    message=BOOKING_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the booking
            booking.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Booking deleted successfully',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== *****
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================
# ***** CRUD API for Review model *****
# ! API to add a new review
# ! Can only be accessed by authenticated users
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_review(request):
    """
    Add a new review.
    Method: POST
    URL: /api/review/add/
    """    
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = ReviewSerializer(data=request.data)

            # Validate and save the review
            if serializer.is_valid():
                serializer.save(is_active=True)  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'review': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Review added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing review
# ! Can only be accessed by authenticated users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_review(request, review_id):
    """
    Edit an existing review.
    Method: PATCH
    URL: /api/review/edit/<review_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the review by ID
            try:
                review = Review.objects.get(id=review_id)
            except Review.DoesNotExist:
                return handle_error_response(
                    details=REVIEW_NOT_FOUND_MESSAGE,
                    message=REVIEW_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = ReviewSerializer(review, data=request.data, partial=True)

            # Validate and save the updated review
            if serializer.is_valid():
                serializer.save(is_active=True)
                response_data = {
                    'data': {
                        'review': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Review updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all reviews or a specific review
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_review(request, review_id=None):
    """
    View reviews or a specific review.
    Method: GET, POST
    URL: /api/review/view/ or /api/review/view/<review_id>/
    """
    try:
        if request.method == 'GET':
            if review_id:
                try:
                    review = Review.objects.get(id=review_id, is_active=True)
                except Review.DoesNotExist:
                    return handle_error_response(
                        details=REVIEW_NOT_FOUND_MESSAGE,
                        message=REVIEW_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = ReviewSerializer(review)
                response_data = {
                    'data': {
                        'review': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Review fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all reviews without pagination
                reviews = Review.objects.filter(is_active=True)
                serializer = ReviewSerializer(reviews, many=True)
                response_data = {
                    'data': {
                        'reviews': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Reviews fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for reviews
            return fetch_paginated_reviews(request)

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to delete a specific review
# ! Can only be accessed by authenticated users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_review(request, review_id):
    """
    Delete a review.
    Method: DELETE
    URL: /api/review/delete/<review_id>/
    """    
    try:
        if request.method == 'DELETE':
            # Try to get the review by ID
            try:
                review = Review.objects.get(id=review_id, is_active=True)
            except Review.DoesNotExist:
                return handle_error_response(
                    details=REVIEW_NOT_FOUND_MESSAGE,
                    message=REVIEW_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the review
            review.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Review deleted successfully',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== *****
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================
# ***** CRUD API for MechanicRating model *****
# ! API to add a new rating
# ! Can only be accessed by authenticated users
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_rating(request):
    """
    Add a new rating.
    Method: POST
    URL: /api/rating/add/
    """
    try:
        if request.method == 'POST':
            # Deserialize the request data
            serializer = MechanicRatingSerializer(data=request.data)

            # Validate and save the rating
            if serializer.is_valid():
                serializer.save(is_active=True)  # Calls the create method of the serializer
                response_data = {
                    'data': {
                        'rating': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_201_CREATED
                    },
                    'message': 'Rating added successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to edit an existing rating
# ! Can only be accessed by authenticated users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_rating(request, rating_id):
    """
    Edit an existing rating.
    Method: PATCH
    URL: /api/rating/edit/<rating_id>/
    """    
    try:
        if request.method == 'PATCH':
            # Try to get the rating by ID
            try:
                rating = MechanicRating.objects.get(id=rating_id)
            except MechanicRating.DoesNotExist:
                return handle_error_response(
                    details=RATING_NOT_FOUND_MESSAGE,
                    message=RATING_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Deserialize the request data with partial updates
            serializer = MechanicRatingSerializer(rating, data=request.data, partial=True)

            # Validate and save the updated rating
            if serializer.is_valid():
                serializer.save(is_active=True)
                response_data = {
                    'data': {
                        'rating': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Rating updated successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # Handling validation errors using the utility function
                return handle_validation_errors(serializer.errors)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to view all ratings or a specific rating
# ! Can be accessed by all users
@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def view_rating(request, rating_id=None):
    """
    View ratings or a specific rating.
    Method: GET, POST
    URL: /api/rating/view/ or /api/rating/view/<rating_id>/
    """    
    try:
        if request.method == 'GET':
            if rating_id:
                try:
                    rating = MechanicRating.objects.get(id=rating_id, is_active=True)
                except MechanicRating.DoesNotExist:
                    return handle_error_response(
                        details=RATING_NOT_FOUND_MESSAGE,
                        message=RATING_NOT_FOUND_MESSAGE,
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = MechanicRatingSerializer(rating)
                response_data = {
                    'data': {
                        'rating': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Rating fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)
            else:
                # View all ratings without pagination
                ratings = MechanicRating.objects.filter(is_active=True)
                serializer = MechanicRatingSerializer(ratings, many=True)
                response_data = {
                    'data': {
                        'ratings': serializer.data,
                        'status': 'success',
                        'code': status.HTTP_200_OK
                    },
                    'message': 'Ratings fetched successfully',
                    'status': True
                }
                return Response(response_data, status=status.HTTP_200_OK)

        elif request.method == 'POST':
            # Handle pagination for ratings
            return fetch_paginated_ratings(request)

        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)


# ! API to delete a specific rating
# ! Can only be accessed by authenticated users
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_rating(request, rating_id):
    """
    Delete a rating.
    Method: DELETE
    URL: /api/rating/delete/<rating_id>/
    """    
    try:
        if request.method == 'DELETE':
            # Try to get the rating by ID
            try:
                rating = MechanicRating.objects.get(id=rating_id, is_active=True)
            except MechanicRating.DoesNotExist:
                return handle_error_response(
                    details=RATING_NOT_FOUND_MESSAGE,
                    message=RATING_NOT_FOUND_MESSAGE,
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Soft delete the rating
            rating.soft_delete()

            response_data = {
                'data': {
                    'status': 'success',
                    'code': status.HTTP_200_OK
                },
                'message': 'Rating deleted successfully',
                'status': True
            }
            return JsonResponse(response_data, status=status.HTTP_200_OK)
        else:
            # Handle invalid method error using the utility function
            return handle_invalid_method()

    except Exception as e:
        # Use the utility function to handle exceptions
        return handle_exception(e)
# ***** =====  END  ===== *****
# ==========================================

# |                                        |

# |   >>>>>>>> END OF CRUD SET >>>>>>>>    |

# |                                        |

# |      Implementing the set of CRUD      |

# |   operations here!                     |

# |                                        |

# |      >>>>>>>>  CRUD SET >>>>>>>>       |

# |                                        |

# ==========================================