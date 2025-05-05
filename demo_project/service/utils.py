# Import necessary modules and utilities
from rest_framework.response import Response
from rest_framework import status

# Import models and serializers
from .models import (
        ServiceType, Part, Vehicle,
        Booking, Review, MechanicRating
    )
from .serializers import (
        ServiceTypeSerializer, PartSerializer, VehicleSerializer,
        BookingSerializer, ReviewSerializer, MechanicRatingSerializer
    )

# Import utility functions
from app.utils import handle_invalid_limit_offset


# ***** Utility functions view APIS *****
# ? Helper function to handle fetching paginated service types
def fetch_paginated_service_types(request):
    """
    Helper function to fetch paginated service types.

    This function retrieves a paginated list of active service types based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `service_types`: Serialized data of the paginated service types.
                - `total_count`: Total number of active service types.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated service types fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """    
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve service types with pagination
    service_types = ServiceType.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(service_types[offset:offset + limit])
    
    # Pass the paginated_data into associated serializer
    serializer = ServiceTypeSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = service_types.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'service_types': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated service types fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)


# ? Helper function to handle fetching paginated parts
def fetch_paginated_parts(request):
    """
    Helper function to fetch paginated parts.

    This function retrieves a paginated list of active parts based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `parts`: Serialized data of the paginated parts.
                - `total_count`: Total number of active parts.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated parts fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve parts with pagination
    parts = Part.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(parts[offset:offset + limit])

    # Pass the paginated_data into associated serializer
    serializer = PartSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = parts.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'parts': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated parts fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)


# ? Helper function to handle fetching paginated vehicles
def fetch_paginated_vehicles(request):
    """
    Helper function to fetch paginated vehicles.

    This function retrieves a paginated list of active vehicles based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `vehicles`: Serialized data of the paginated vehicles.
                - `total_count`: Total number of active vehicles.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated vehicles fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve vehicles with pagination
    vehicles = Vehicle.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(vehicles[offset:offset + limit])
    
    # Pass the paginated_data into associated serializer
    serializer = VehicleSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = vehicles.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'vehicles': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated vehicles fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)


# ? Helper function to handle fetching paginated bookings
def fetch_paginated_bookings(request):
    """
    Helper function to fetch paginated bookings.

    This function retrieves a paginated list of active bookings based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `bookings`: Serialized data of the paginated bookings.
                - `total_count`: Total number of active bookings.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated bookings fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve bookings with pagination
    bookings = Booking.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(bookings[offset:offset + limit])
    
    # Pass the paginated_data into associated serializer
    serializer = BookingSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = bookings.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'bookings': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated bookings fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)


# ? Helper function to handle fetching paginated reviews
def fetch_paginated_reviews(request):
    """
    Helper function to fetch paginated reviews.

    This function retrieves a paginated list of active reviews based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `reviews`: Serialized data of the paginated reviews.
                - `total_count`: Total number of active reviews.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated reviews fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve reviews with pagination
    reviews = Review.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(reviews[offset:offset + limit])
    
    # Pass the paginated_data into associated serializer
    serializer = ReviewSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = reviews.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'reviews': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated reviews fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)


# ? Helper function to handle fetching paginated ratings
def fetch_paginated_ratings(request):
    """
    Helper function to fetch paginated ratings.

    This function retrieves a paginated list of active ratings based on the provided
    `limit` and `offset` parameters. It ensures that the `limit` and `offset` are non-negative
    and returns a structured response containing the paginated data, total count, page count,
    current page, and other metadata.

    Args:
        request (HttpRequest): The request object containing `limit` and `offset` parameters
                                in the request data. Defaults to `limit=10` and `offset=0` if
                                not provided.

    Returns:
        Response: A Django REST Framework Response object containing:
            - `data`: A dictionary with the following keys:
                - `ratings`: Serialized data of the paginated ratings.
                - `total_count`: Total number of active ratings.
                - `page_count`: Total number of pages based on the limit.
                - `current_page`: Current page number.
                - `limit`: Number of items per page.
                - `offset`: Starting index of the paginated data.
                - `has_next`: Boolean indicating if there is a next page.
                - `status`: Status of the response ('success').
                - `code`: HTTP status code (200).
            - `message`: A success message ('Paginated ratings fetched successfully').
            - `status`: Boolean indicating the success of the operation (True).

    Raises:
        Response: If `limit` or `offset` is negative, returns an error response using
                    `handle_invalid_limit_offset()`.
    """
    limit = int(request.data.get('limit', 10))  # Default limit is 10
    offset = int(request.data.get('offset', 0))  # Default offset is 0

    # Ensure limit and offset are non-negative
    if limit < 0 or offset < 0:
        return handle_invalid_limit_offset()

    # Retrieve ratings with pagination
    ratings = MechanicRating.objects.filter(is_active=True).order_by('-created_at')

    # Slice the queryset using limit and offset
    paginated_data = list(ratings[offset:offset + limit])
    
    # Pass the paginated_data into associated serializer
    serializer = MechanicRatingSerializer(paginated_data, many=True)

    # Get the total number of items
    total_items = ratings.count()

    # Calculate page_count and current_page
    if limit > 0:
        page_count = (total_items + limit - 1) // limit  # Round up the division
        current_page = (offset // limit) + 1  # Determine the current page
    else:
        page_count = 0
        current_page = 0

    # Check if there's a next page
    has_next = (offset + limit) < total_items

    return Response({
        'data': {
            'ratings': serializer.data,
            'total_count': total_items,
            'page_count': page_count,
            'current_page': current_page,
            'limit': limit,
            'offset': offset,
            'has_next': has_next,
            'status': 'success',
            'code': status.HTTP_200_OK
        },
        'message': 'Paginated ratings fetched successfully',
        'status': True
    }, status=status.HTTP_200_OK)
# ***** =====  END  ===== ******