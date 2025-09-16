"""
Centralized error handling utilities for the psychology booking system.
This module provides standardized error responses and logging.
"""

import logging
from flask import jsonify
from functools import wraps

# Configure logging
logger = logging.getLogger(__name__)

class BookingSystemError(Exception):
    """Base exception for booking system errors"""
    def __init__(self, message, code="system_error", status_code=500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)

class ServerError(BookingSystemError):
    """Raised when there's a server-side error"""
    def __init__(self, message="Internal server error"):
        super().__init__(message, "server_error", 500)

class ValidationError(BookingSystemError):
    """Raised when input validation fails"""
    def __init__(self, message, field=None):
        self.field = field
        super().__init__(message, "validation_error", 400)

class NotFoundError(BookingSystemError):
    """Raised when a resource is not found"""
    def __init__(self, resource_type, resource_id=None):
        message = f"{resource_type} not found"
        if resource_id:
            message += f" (ID: {resource_id})"
        super().__init__(message, "not_found", 404)

class DatabaseError(BookingSystemError):
    """Raised when database operations fail"""
    def __init__(self, message, operation=None):
        self.operation = operation
        super().__init__(message, "database_error", 500)

class AuthenticationError(BookingSystemError):
    """Raised when authentication fails"""
    def __init__(self, message="Authentication failed"):
        super().__init__(message, "authentication_error", 401)

class AuthorizationError(BookingSystemError):
    """Raised when authorization fails"""
    def __init__(self, message="Access denied"):
        super().__init__(message, "authorization_error", 403)

class InsufficientCreditsError(BookingSystemError):
    """Raised when user has insufficient credits"""
    def __init__(self, required_credits, available_credits):
        message = f"Insufficient credits. Required: {required_credits}, Available: {available_credits}"
        super().__init__(message, "insufficient_credits", 400)

def handle_error(error):
    """Convert exceptions to standardized JSON responses"""
    if isinstance(error, BookingSystemError):
        logger.warning(f"{error.code}: {error.message}")
        return jsonify({
            "success": False,
            "error": error.message,
            "code": error.code
        }), error.status_code
    else:
        # Unexpected error
        logger.error(f"Unexpected error: {str(error)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": "An internal error occurred",
            "code": "internal_error"
        }), 500

def with_error_handling(func):
    """Decorator to add standardized error handling to functions"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except BookingSystemError as e:
            return handle_error(e)
        except Exception as e:
            return handle_error(e)
    return wrapper

def validate_required_fields(data, required_fields):
    """Validate that all required fields are present in data"""
    missing_fields = []
    for field in required_fields:
        if not data.get(field):
            missing_fields.append(field)
    
    if missing_fields:
        raise ValidationError(f"Missing required fields: {', '.join(missing_fields)}")

def validate_user_exists(supabase, user_id):
    """Validate that a user exists in the database"""
    result = supabase.table('users').select('id').eq('id', user_id).execute()
    if not result.data:
        raise NotFoundError("User", user_id)
    return result.data[0]

def validate_psychologist_exists(supabase, psychologist_id):
    """Validate that a psychologist exists in the database"""
    result = supabase.table('psychologists').select('id').eq('id', psychologist_id).execute()
    if not result.data:
        raise NotFoundError("Psychologist", psychologist_id)
    return result.data[0]

def validate_booking_exists(supabase, booking_id):
    """Validate that a booking exists in the database"""
    result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
    if not result.data:
        raise NotFoundError("Booking", booking_id)
    return result.data[0]

def safe_database_operation(supabase, operation_name, operation_func):
    """Safely execute a database operation with proper error handling"""
    try:
        result = operation_func()
        if hasattr(result, 'data') and not result.data:
            raise DatabaseError(f"No data returned from {operation_name}")
        return result
    except Exception as e:
        logger.error(f"Database operation '{operation_name}' failed: {str(e)}")
        raise DatabaseError(f"Failed to {operation_name}")

def success_response(data=None, message="Operation successful", status_code=200):
    """Create a standardized success response"""
    response = {
        "success": True,
        "message": message
    }
    if data is not None:
        response["data"] = data
    return jsonify(response), status_code
