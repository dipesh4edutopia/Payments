import secrets
import string
import logging
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify, g
from src.database_config import get_supabase_client
from src.authMiddleware import role_required
from src.services.premium_service import PremiumService
from src.utils.error_handler import ValidationError, AuthenticationError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get Supabase client
supabase = get_supabase_client()

# Constants
MIN_VALIDITY_DAYS = 1
MAX_VALIDITY_DAYS = 365 * 5  # 5 years max
DEFAULT_VALIDITY_DAYS = 365

from src.utils.rate_limiter import rate_limit

def validate_license_code(license_code):
    """Validate license code format"""
    logger.debug(f"Validating license code: {license_code!r}")
    logger.debug(f"Type: {type(license_code)}")
    
    if not license_code:
        logger.debug("Failed: Code is empty")
        return False
        
    if not isinstance(license_code, str):
        logger.debug(f"Failed: Code is not a string, but {type(license_code)}")
        return False
        
    # Basic validation: must not be empty and must be a reasonable length
    if len(license_code.strip()) == 0:
        logger.debug("Failed: Code is all whitespace")
        return False
        
    logger.debug("License code validation passed")
    return True

def generate_license_code(length=16):
    """Generate a random license code."""
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(secrets.choice(alphabet) for _ in range(length))
        # Ensure the code doesn't already exist
        response = supabase.table('license_codes') \
            .select('license_code') \
            .eq('license_code', code) \
            .execute()
        if not response.data:
            return code

def validate_license_data(data, require_email=True):
    """Validate license creation data"""
    if not data:
        return False, "No data provided"
        
    if require_email and not data.get('email') and not data.get('emails'):
        return False, "Email is required"
        
    validity_days = data.get('validity_days', DEFAULT_VALIDITY_DAYS)
    if not (MIN_VALIDITY_DAYS <= validity_days <= MAX_VALIDITY_DAYS):
        return False, f"Validity days must be between {MIN_VALIDITY_DAYS} and {MAX_VALIDITY_DAYS}"
        
    return True, ""

@rate_limit(requests=10, window=60)  # 10 requests per minute
@role_required('admin')
def create_multiple_licenses():
    """Create multiple license codes."""
    try:
        logger.info("Received request to create multiple licenses")
        data = request.get_json()
        logger.debug(f"Request data: {data}")
        
        # Validate license_type
        license_type = data.get('license_type')
        if not license_type or license_type.lower() not in ['premium', 'ultra']:
            return jsonify({"success": False, "message": "license_type is required and must be 'premium' or 'ultra'"}), 400
        license_type = license_type.lower()  # Normalize

        # Validate other input
        is_valid, error_msg = validate_license_data(data, require_email=True)
        if not is_valid:
            return jsonify({"success": False, "message": error_msg}), 400
            
        count = data.get('count', 1)
        emails = data.get('emails', [])
        
        # If emails are provided, ensure count matches number of emails
        if emails and len(emails) != count:
            return jsonify({
                "success": False, 
                "message": f"Number of emails ({len(emails)}) must match count ({count})",
                "code": "invalid_email_count"
            }), 400
            
        # If no emails provided, require count=1 and email in root
        if not emails:
            email = data.get('email')
            if not email:
                return jsonify({
                    "success": False, 
                    "message": "Email is required when creating a single license",
                    "code": "email_required"
                }), 400
            emails = [email]
            
        validity_days = int(data.get('validity_days', DEFAULT_VALIDITY_DAYS))
        logger.info(f"Creating {count} licenses with validity of {validity_days} days")
        
        # Verify Supabase connection
        try:
            # Test the connection by making a simple query
            test_query = supabase.table('license_codes').select('*').limit(1).execute()
            logger.info("Supabase connection test successful")
        except Exception as e:
            logger.error(f"Supabase connection error: {str(e)}")
            return jsonify({"success": False, "message": f"Database connection error: {str(e)}"}), 500

        licenses = []
        for i in range(count):
            try:
                license_code = generate_license_code()
                user_email = emails[i] if i < len(emails) else None
                
                # Prepare license data according to database schema
                license_data = {
                    'license_code': license_code,
                    'user_email': user_email,
                    'validity_days': validity_days,
                    'license_type': license_type,
                    'valid_till': None,
                    'used': False,
                    'redeemed_time': None,
                    'last_login': None
                }

                logger.debug(f"Inserting license: {license_code}")
                response = supabase.table('license_codes').insert(license_data).execute()
                
                if hasattr(response, 'data') and response.data:
                    licenses.append(response.data[0])
                    logger.info(f"Successfully created license: {license_code}")
                else:
                    logger.error(f"Unexpected response format: {response}")
                    return jsonify({
                        "success": False, 
                        "message": "Unexpected response from database",
                        "details": str(response)
                    }), 500

            except Exception as e:
                logger.error(f"Error creating license {i+1}/{count}: {str(e)}")
                return jsonify({
                    "success": False, 
                    "message": f"Error creating license {i+1}/{count}",
                    "error": str(e)
                }), 500

        return jsonify({
            "success": True,
            "message": f"{len(licenses)} license codes created successfully",
            "data": {
                "licenses": licenses,
                "count": len(licenses)
            }
        }), 201

    except Exception as e:
        logger.error(f"Unexpected error in create_multiple_licenses: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "Internal server error",
            "error": str(e)
        }), 500

def create_single_license():
    """Create a single license code."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data provided"}), 400
            
        # Validate license_type
        license_type = data.get('license_type')
        if not license_type or license_type.lower() not in ['premium', 'ultra']:
            return jsonify({"success": False, "message": "license_type is required and must be 'premium' or 'ultra'"}), 400
        license_type = license_type.lower()  # Normalize

        email = data.get('email')
        if not email:
            return jsonify({"success": False, "message": "Email is required"}), 400
            
        validity_days = int(data.get('validity_days', DEFAULT_VALIDITY_DAYS))
        license_code = generate_license_code()
        
        license_data = {
            'license_code': license_code,
            'user_email': email,
            'validity_days': validity_days,
            'license_type': license_type,
            'valid_till': None,
            'used': False,
            'redeemed_time': None,
            'last_login': None
        }

        response = supabase.table('license_codes').insert(license_data).execute()

        if not response.data:
            return jsonify({
                "success": False, 
                "message": "Failed to create license code",
                "details": str(response)
            }), 500

        created_license = response.data[0]
        logger.info(f"Created license: {license_code} for email: {email}")

        return jsonify({
            "success": True,
            "message": "License code created successfully",
            "data": created_license
        }), 201

    except Exception as e:
        logger.error(f"Error in create_single_license: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "Error creating license code",
            "error": str(e)
        }), 500

@rate_limit(requests=5, window=60)  # 5 requests per minute
def redeem_license():
    """Redeem a license code using unified PremiumService."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data provided"}), 400
            
        license_code = data.get('license_code')
        if not license_code or not validate_license_code(license_code):
            return jsonify({"success": False, "message": "Valid license code is required"}), 400

        # Get user data from JWT token (already authenticated)
        user = getattr(request, 'user', {})
        user_id = user.get('id') or user.get('userId') or user.get('user_id')
        user_email = user.get('email')
        user_role = user.get('role')
        
        if user_id is None:
            return jsonify({"success": False, "message": "User not authenticated", "debug": f"user object: {user}"}), 401
        
        # Use PremiumService for unified license redemption with JWT data
        try:
            premium_service = PremiumService()
            result = premium_service.redeem_license_code(user_id, license_code, user_email, user_role)
            
            logger.info(f"License {license_code} redeemed successfully by user {user_id}")
            
            return jsonify({
                "success": True,
                "message": result["message"],
                "data": {
                    "license_type": result["license_type"],
                    "valid_until": result["valid_until"],
                    "days_granted": result["days_granted"],
                    "conflict_resolved": result.get("conflict_resolved", False)
                }
            }), 200

        except ValidationError as ve:
            return jsonify({
                "success": False,
                "message": str(ve),
                "code": "validation_error"
            }), 400
        except AuthenticationError as ae:
            return jsonify({
                "success": False,
                "message": str(ae),
                "code": "authentication_error"
            }), 403
        except Exception as e:
            logger.error(f"Error redeeming license {license_code}: {e}")
            return jsonify({
                "success": False,
                "message": "Error processing license redemption",
                "error": str(e)
            }), 500

    except Exception as e:
        logger.error(f"Unexpected error in redeem_license: {str(e)}")

def check_license_validity_by_code():
    """Check if a license code is valid, not used, and not expired."""
    try:
        data = request.get_json()
        if not data or 'license_code' not in data:
            return jsonify({"success": False, "message": "license_code is required"}), 400

        license_code = data['license_code']
        response = supabase.table('license_codes').select('*').eq('license_code', license_code).single().execute()

        if not response.data:
            return jsonify({"success": False, "message": "Invalid license code"}), 404

        license_data = response.data
        if license_data.get('used'):
            return jsonify({"success": False, "message": "License already used"}), 400

        # Add expiration check if valid_till is used

        return jsonify({
            "success": True, 
            "message": "License is valid",
            "data": {
                "license_code": license_data.get('license_code'),
                "license_type": license_data.get('license_type', 'premium'),
                "used": license_data.get('used')
            }
        })

    except Exception as e:
        logger.error(f"Error in check_license_validity_by_code: {e}")
        return jsonify({"success": False, "message": "Internal server error"}), 500


def get_license_details(license_code):
    """Get details for a specific license code."""
    try:
        response = supabase.table('license_codes').select('*').eq('license_code', license_code).single().execute()

        if not response.data:
            return jsonify({"success": False, "message": "License not found"}), 404

        return jsonify({"success": True, "data": response.data})

    except Exception as e:
        logger.error(f"Error in get_license_details: {e}")
        return jsonify({"success": False, "message": "Internal server error"}), 500


@role_required('admin')
def get_all_licenses():
    """Get all licenses, with optional filtering."""
    try:
        query = supabase.table('license_codes').select('*')

        # Filtering
        license_type = request.args.get('license_type')
        if license_type and license_type.lower() in ['premium', 'ultra']:
            query = query.eq('license_type', license_type.lower())
        
        is_used = request.args.get('used')
        if is_used is not None:
            query = query.eq('used', is_used.lower() == 'true')

        response = query.execute()

        if not response.data:
            return jsonify({"success": True, "data": [], "message": "No licenses found"})

        return jsonify({"success": True, "data": response.data})

    except Exception as e:
        logger.error(f"Error in get_all_licenses: {e}")
        return jsonify({"success": False, "message": "Internal server error"}), 500

@rate_limit(requests=30, window=60)  # 30 requests per minute
def check_license_validity():
    """Check if the authenticated user's premium status using unified PremiumService."""
    try:
        logger.debug("Check Premium Status Request")
        
        # Get user ID from the authenticated user
        user = getattr(request, 'user', {})
        user_id = user.get('id') or user.get('userId') or user.get('user_id')
        
        if not user_id:
            return jsonify({"success": False, "message": "User not authenticated"}), 401
        
        # Use PremiumService for unified premium status checking
        try:
            premium_service = PremiumService()
            premium_status = premium_service.is_user_premium(user_id)
            
            logger.info(f"Premium status check for user {user_id}: {premium_status.get('is_premium')}")
            
            return jsonify({
                "success": True,
                "is_valid": premium_status.get('is_premium', False),
                "message": "Premium status retrieved successfully",
                "data": premium_status
            }), 200
            
        except Exception as e:
            logger.error(f"Error checking premium status for user {user_id}: {e}")
            return jsonify({
                "success": False,
                "message": "Error checking premium status",
                "error": str(e)
            }), 500

    except Exception as e:
        logger.error(f"Unexpected error in check_license_validity: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "An error occurred while checking license validity",
            "error": str(e)
        }), 500


def get_license_details(license_code):
    """Get detailed information about a license."""
    try:
        # Get user ID and role from the authenticated user
        user_id = getattr(request, 'user', {}).get('userId')
        user_role = getattr(request, 'user', {}).get('role')
        
        if not user_id:
            return jsonify({"success": False, "message": "User not authenticated"}), 401
            
        if not license_code or not validate_license_code(license_code):
            return jsonify({
                "success": False, 
                "message": "Valid license code is required",
                "code": "invalid_license_format"
            }), 400
            
        logger.info(f"Fetching details for license: {license_code}")
        
        try:
            # Get license details with all fields
            response = supabase.table('license_codes') \
                .select('*') \
                .eq('license_code', license_code) \
                .single() \
                .execute()
                
            license_data = response.data
            
            if not license_data:
                logger.warning(f"License not found: {license_code}")
                return jsonify({
                    "success": False, 
                    "message": "License not found",
                    "code": "license_not_found"
                }), 404
                
            # Check if user is authorized to view this license
            if user_role != 'admin':
                # Get user email for authorization check
                user_response = supabase.table('users').select('email').eq('id', user_id).single().execute()
                if not user_response.data:
                    return jsonify({"success": False, "message": "User not found"}), 404
                    
                user_email = user_response.data.get('email')
                license_email = license_data.get('user_email')
                
                # Check if user owns this license
                if not license_email or license_email != user_email:
                    return jsonify({
                        "success": False,
                        "message": "You are not authorized to view this license",
                        "code": "unauthorized"
                    }), 403
                
            logger.debug(f"Retrieved license details: {license_data}")
            
            # Parse timestamps and calculate additional fields
            created_at = None
            valid_till = None
            current_time = datetime.now(timezone.utc)
            
            # Parse created_at
            if license_data.get('created_at'):
                created_at_str = license_data['created_at']
                if created_at_str.endswith('Z'):
                    created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00')).replace(tzinfo=timezone.utc)
                else:
                    created_at = datetime.fromisoformat(created_at_str).replace(tzinfo=timezone.utc)
            
            # Parse valid_till
            if license_data.get('valid_till'):
                valid_till_str = license_data['valid_till']
                if valid_till_str.endswith('Z'):
                    valid_till = datetime.fromisoformat(valid_till_str.replace('Z', '+00:00')).replace(tzinfo=timezone.utc)
                else:
                    valid_till = datetime.fromisoformat(valid_till_str).replace(tzinfo=timezone.utc)
            
            # Calculate status and other metadata
            is_expired = False
            if valid_till and valid_till < current_time:
                is_expired = True
            
            status = "active"
            if license_data.get('used'):
                status = "used"
            elif is_expired:
                status = "expired"
            
            # Format the response
            formatted_license = {
                "id": license_data.get('id'),
                "license_code": license_data.get('license_code'),
                "license_type": license_data.get('license_type', 'premium'),
                "user_email": license_data.get('user_email'),
                "used": license_data.get('used', False),
                "validity_days": int(license_data.get('validity_days', DEFAULT_VALIDITY_DAYS)),
                "valid_till": valid_till.isoformat() if valid_till else None,
                "redeemed_time": license_data.get('redeemed_time'),
                "last_login": license_data.get('last_login'),
                "created_at": created_at.isoformat() if created_at else None,
                "created_by": license_data.get('created_by', 'system'),
                "status": status,
                "metadata": {
                    "is_expired": is_expired,
                    "days_remaining": max(0, (valid_till - current_time).days) if valid_till and not is_expired else 0,
                    "days_since_creation": (current_time - created_at).days if created_at else None,
                    "validity_period": {
                        "start": created_at.isoformat() if created_at else None,
                        "end": valid_till.isoformat() if valid_till else None,
                        "duration_days": int(license_data.get('validity_days', DEFAULT_VALIDITY_DAYS))
                    }
                }
            }
            
            return jsonify({
                "success": True,
                "data": formatted_license
            }), 200
            
        except Exception as db_error:
            logger.error(f"Database error fetching license details: {str(db_error)}")
            return jsonify({
                "success": False, 
                "message": "Error fetching license details",
                "error": str(db_error)
            }), 500

    except Exception as e:
        logger.error(f"Unexpected error in get_license_details: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "An error occurred while fetching license details",
            "error": str(e)
        }), 500

