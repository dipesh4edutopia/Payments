"""
Premium Middleware for Psychology Booking System
Provides decorators and middleware for protecting premium routes and features
"""

import logging
from functools import wraps
from flask import request, jsonify

from ..services.premium_service import PremiumService
from ..utils.error_handler import AuthenticationError

logger = logging.getLogger(__name__)

def require_premium(plan_type=None, feature=None):
    """
    Decorator to require premium access for a route
    
    Args:
        plan_type (str, optional): Specific plan type required ('premium', 'ultra')
        feature (str, optional): Specific feature required
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get user ID from authenticated user
                user = getattr(request, 'user', {})
                user_id = user.get('id') or user.get('userId') or user.get('user_id')
                
                if user_id is None:
                    return jsonify({
                        "success": False,
                        "message": "Authentication required",
                        "code": "auth_required"
                    }), 401
                
                # Check premium status
                premium_service = PremiumService()
                
                if plan_type:
                    # Check for specific plan type
                    if not premium_service.validate_premium_access(user_id, plan_type):
                        premium_status = premium_service.is_user_premium(user_id)
                        current_plan = premium_status.get('plan_type')
                        
                        return jsonify({
                            "success": False,
                            "message": f"This feature requires {plan_type} plan. Current plan: {current_plan or 'none'}",
                            "code": "insufficient_plan",
                            "required_plan": plan_type,
                            "current_plan": current_plan,
                            "upgrade_needed": True
                        }), 403
                else:
                    # Check for any premium access
                    if not premium_service.validate_premium_access(user_id):
                        return jsonify({
                            "success": False,
                            "message": "This feature requires premium access",
                            "code": "premium_required",
                            "upgrade_needed": True
                        }), 403
                
                # If feature-specific check is needed
                if feature:
                    features = premium_service.get_premium_features_for_user(user_id)
                    if not features.get('has_premium') or feature not in features.get('features', []):
                        return jsonify({
                            "success": False,
                            "message": f"This feature '{feature}' is not available in your current plan",
                            "code": "feature_not_available",
                            "available_features": features.get('features', []),
                            "upgrade_needed": True
                        }), 403
                
                # Add premium info to request for use in the route
                request.premium_status = premium_service.is_user_premium(user_id)
                request.premium_features = premium_service.get_premium_features_for_user(user_id)
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Error in premium middleware: {e}")
                return jsonify({
                    "success": False,
                    "message": "Error checking premium access",
                    "code": "premium_check_error"
                }), 500
        
        return decorated_function
    return decorator

def premium_info():
    """
    Decorator to add premium information to request without enforcing access
    Useful for routes that want to show different content based on premium status
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get user ID from authenticated user
                user = getattr(request, 'user', {})
                user_id = user.get('id') or user.get('userId') or user.get('user_id')
                
                if user_id:
                    premium_service = PremiumService()
                    request.premium_status = premium_service.is_user_premium(user_id)
                    request.premium_features = premium_service.get_premium_features_for_user(user_id)
                else:
                    request.premium_status = {"is_premium": False, "plan_type": None}
                    request.premium_features = {"has_premium": False, "features": []}
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Error in premium info middleware: {e}")
                # Continue without premium info if there's an error
                request.premium_status = {"is_premium": False, "plan_type": None}
                request.premium_features = {"has_premium": False, "features": []}
                return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def check_booking_limits(booking_count_limit=None):
    """
    Decorator to check booking limits based on premium status
    
    Args:
        booking_count_limit (int, optional): Limit for non-premium users
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get user ID from authenticated user
                user = getattr(request, 'user', {})
                user_id = user.get('id') or user.get('userId') or user.get('user_id')
                
                if user_id is None:
                    return jsonify({
                        "success": False,
                        "message": "Authentication required",
                        "code": "auth_required"
                    }), 401
                
                premium_service = PremiumService()
                premium_status = premium_service.is_user_premium(user_id)
                
                # Premium users have unlimited bookings
                if premium_status.get('is_premium'):
                    request.premium_status = premium_status
                    request.booking_limit = None  # Unlimited
                    return f(*args, **kwargs)
                
                # Non-premium users have limits
                if booking_count_limit:
                    # Here you would check current booking count against limit
                    # This is a placeholder - implement actual booking count logic
                    request.booking_limit = booking_count_limit
                    
                    # You can add actual booking count checking here
                    # For now, we'll just add the limit to the request
                
                request.premium_status = premium_status
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Error in booking limits middleware: {e}")
                return jsonify({
                    "success": False,
                    "message": "Error checking booking limits",
                    "code": "booking_limit_error"
                }), 500
        
        return decorated_function
    return decorator

class PremiumMiddleware:
    """
    Class-based middleware for premium features
    """
    
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the middleware with Flask app"""
        app.before_request(self.before_request)
    
    def before_request(self):
        """Add premium context to all requests if user is authenticated"""
        try:
            user = getattr(request, 'user', {})
            user_id = user.get('id') or user.get('userId') or user.get('user_id')
            
            if user_id:
                premium_service = PremiumService()
                request.premium_context = {
                    'status': premium_service.is_user_premium(user_id),
                    'features': premium_service.get_premium_features_for_user(user_id)
                }
            else:
                request.premium_context = {
                    'status': {"is_premium": False, "plan_type": None},
                    'features': {"has_premium": False, "features": []}
                }
        except Exception as e:
            logger.error(f"Error in premium middleware before_request: {e}")
            # Set default context on error
            request.premium_context = {
                'status': {"is_premium": False, "plan_type": None},
                'features': {"has_premium": False, "features": []}
            }
