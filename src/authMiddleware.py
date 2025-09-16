import jwt
import os
import logging
import datetime
from functools import wraps
from flask import request, jsonify, current_app

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# JWT configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY environment variable is not set")

# Token expiration in days (configurable via environment variable)
JWT_EXPIRATION_DAYS = int(os.getenv("JWT_EXPIRATION_DAYS", "7"))

def generate_jwt_token(user_id, role, psychologist_id=None, user_email=None):
    """Generate a standardized JWT token with secure defaults
    
    Args:
        user_id: The user's unique identifier (str or UUID)
        role: User role (user, psychologist, admin)
        psychologist_id: Optional psychologist ID if user is a psychologist
        
    Returns:
        str: JWT token string
        
    Raises:
        ValueError: If required parameters are missing or invalid
    """
    if user_id is None:
        raise ValueError("User ID is required")
    if not role or role not in ['user', 'psychologist', 'admin']:
        raise ValueError("Invalid or missing user role")

    # Standard claims (https://tools.ietf.org/html/rfc7519#section-4.1)
    current_time = datetime.datetime.utcnow()
    expiry_time = current_time + datetime.timedelta(days=JWT_EXPIRATION_DAYS)
    
    payload = {
        # Standard JWT claims
        "sub": str(user_id),  # Subject (user identifier)
        "iat": current_time,  # Issued at
        "exp": expiry_time,   # Expiry time
        # Custom claims
        "role": role,
        "email": user_email,  # Add email to token
        "iss": "psychology-booking-system"  # Issuer
    }
    
    # Add role-specific claims
    if role == 'psychologist' and psychologist_id:
        payload['psychologist_id'] = str(psychologist_id)
    
    # For backward compatibility (deprecate these in future versions)
    payload['userId'] = str(user_id)
    payload['user_id'] = str(user_id)
    
    try:
        token = jwt.encode(payload, JWT_SECRET_KEY, algorithm="HS256")
        return token
    except Exception as e:
        logger.error(f"Error generating JWT token: {str(e)}")
        raise ValueError("Failed to generate authentication token")

def authenticate_jwt(f):
    """Decorator to authenticate JWT tokens for all user types
    
    Validates JWT token and sets request.user with standardized user data.
    
    Returns:
        401 Unauthorized: If token is missing, invalid, or expired
        403 Forbidden: If token is valid but doesn't have required claims
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get authorization header
        auth_header = request.headers.get('Authorization')
        
        # Validate authorization header format
        if not auth_header or not isinstance(auth_header, str):
            logger.warning(f"Missing Authorization header for {request.method} {request.path}")
            return jsonify({
                "success": False,
                "error": "Missing or invalid Authorization header",
                "code": "missing_auth_header"
            }), 401
            
        # Extract token from header (robust split)
        try:
            parts = auth_header.strip().split(' ', 1)
            if len(parts) != 2:
                raise ValueError("Malformed Authorization header")
            scheme, token = parts[0], parts[1]
            if scheme.lower() != 'bearer':
                logger.warning(f"Invalid authorization scheme: {scheme}")
                return jsonify({
                    "success": False,
                    "error": "Invalid authorization scheme. Use 'Bearer'.",
                    "code": "invalid_auth_scheme"
                }), 401
                
            if not token:
                logger.warning("Empty token provided")
                return jsonify({
                    "success": False,
                    "error": "No authentication token provided",
                    "code": "missing_token"
                }), 401
                
        except ValueError:
            logger.warning("Malformed Authorization header")
            return jsonify({
                "success": False,
                "error": "Malformed Authorization header. Expected: 'Bearer <token>'",
                "code": "malformed_auth_header"
            }), 401
        
        # Validate and decode token
        try:
            # Decode token with leeway for clock skew (60 seconds)
            decoded = jwt.decode(
                token, 
                JWT_SECRET_KEY, 
                algorithms=["HS256"],
                options={"require": ["exp", "iat", "sub"], "verify_signature": True, "verify_exp": True, "verify_iat": True},
                leeway=60
            )
            
            # Standardize request.user object with only necessary fields
            user_id = decoded.get('sub')
            role = decoded.get('role', 'user')
            
            if not user_id:
                logger.warning("Token missing required 'sub' claim")
                return jsonify({
                    "success": False,
                    "error": "Invalid token: missing subject claim",
                    "code": "invalid_token"
                }), 401
            
            # Convert UUID admin tokens to integer for backward compatibility
            if user_id == '00000000-0000-0000-0000-000000000000':
                user_id = 0
            elif user_id.isdigit():
                user_id = int(user_id)
            
            # Set user context with email from token
            request.user = {
                'id': user_id,
                'role': role,
                'email': decoded.get('email'),  # Add email from JWT token
                # Backward compatibility
                'user_id': user_id,
                'userId': user_id,
                # Additional context
                'is_authenticated': True,
                'token_exp': decoded.get('exp')
            }
            
            # Add role-specific data
            if role == 'psychologist' and 'psychologist_id' in decoded:
                request.user['psychologist_id'] = decoded['psychologist_id']
            
            logger.info(f"JWT Authentication successful - User ID: {user_id}, Role: {role}, Email: {decoded.get('email')}")
            return f(*args, **kwargs)
            
        except jwt.ExpiredSignatureError:
            logger.warning("Expired token attempt")
            return jsonify({
                "success": False,
                "error": "Token has expired. Please log in again.",
                "code": "token_expired"
            }), 401
        except jwt.InvalidIssuerError:
            logger.warning("Invalid token issuer")
            return jsonify({
                "success": False,
                "error": "Invalid token issuer",
                "code": "invalid_token"
            }), 401
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token provided: {str(e)}")
            return jsonify({
                "success": False,
                "error": "Invalid authentication token",
                "code": "invalid_token",
                "debug": str(e)
            }), 401
        except Exception as e:
            logger.error(f"Unexpected error during token validation: {str(e)}")
            return jsonify({
                "success": False,
                "error": "Authentication failed",
                "code": "auth_error",
                "debug": str(e)
            }), 401
    
    return decorated_function

def authenticate_jwt_psychologist(f):
    """Decorator to authenticate psychologist JWT tokens"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(' ')[1]
            
            try:
                decoded = jwt.decode(token, JWT_SECRET_KEY, algorithms=["HS256"])
                request.user = decoded  # Contains psychologistId, role, email, etc.
                return f(*args, **kwargs)
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token has expired"}), 403
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 403
        else:
            return jsonify({"error": "Authorization token required"}), 401
    
    return decorated_function

def role_required(*roles):
    """Decorator to require specific user role(s) for route access.
    
    Args:
        *roles: One or more allowed roles (e.g., 'admin', 'psychologist', 'user')
        
    Usage:
        @app.route('/admin')
        @authenticate_jwt
        @role_required('admin')
        def admin_dashboard():
            return "Admin Dashboard"
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'user') or 'role' not in request.user:
                return jsonify({
                    "success": False,
                    "error": "Authentication required",
                    "code": "authentication_required"
                }), 401
                
            user_role = request.user.get('role')
            
            if not roles:  # If no roles specified, any authenticated user can access
                return f(*args, **kwargs)
                
            if user_role not in roles:
                return jsonify({
                    "success": False,
                    "error": f"Insufficient permissions. Required role(s): {', '.join(roles)}",
                    "code": "insufficient_permissions"
                }), 403
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
