import os
import re
import logging
import datetime
import random
from functools import wraps
from flask import request, jsonify, current_app
from postgrest.exceptions import APIError
from werkzeug.security import generate_password_hash, check_password_hash
from src.utils.error_handler import DatabaseError
from src.config import get_supabase_client, get_supabase_service_client, settings
from src.authMiddleware import generate_jwt_token
from src.services.user_service import UserService
from src.routes.otp import send_email_otp

from src.utils.error_handler import (
    with_error_handling, ValidationError, AuthenticationError, 
    NotFoundError, success_response
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_EMAIL_LENGTH = 255
MAX_USERNAME_LENGTH = 50

# Email validation regex
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

@with_error_handling
def login_user():
    """Authenticate user and return JWT token. Handles admin and regular users."""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")

    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        raise ValidationError("Email and password are required")

    # --- Admin Login Check ---
    admin_email = settings.admin_email
    admin_password = settings.admin_password

    if admin_email and email == admin_email:
        if admin_password and password == admin_password:
            logger.info(f"Admin login successful for: {email}")
            token = generate_jwt_token(user_id=0, role='admin', user_email=email)
            return success_response(
                data={"token": token, "user": {"email": admin_email, "role": "admin"}},
                message="Admin login successful"
            )
        else:
            logger.warning(f"Admin login failed (invalid password) for: {email}")
            raise AuthenticationError("Invalid email or password")

    # --- Regular User Login ---
    user_service = UserService()
    user, token = user_service.authenticate_user(email, password)
    
    # Generate proper JWT token
    role = user.get('role', 'user')
    psychologist_id = None
    if role == 'psychologist':
        # Allow optional psychologist_id in login for psychologists (validated)
        requested_psychologist_id = data.get('psychologist_id')
        if requested_psychologist_id:
            try:
                sb = get_supabase_client()
                check = sb.table('psychologists').select('id').eq('id', requested_psychologist_id).execute()
                if check.data:
                    psychologist_id = requested_psychologist_id
                else:
                    logger.warning(f"Provided psychologist_id not found: {requested_psychologist_id}")
            except Exception as e:
                logger.error(f"Error validating psychologist_id during login: {str(e)}")
                # Generate JWT token with proper claims including email
    token = generate_jwt_token(
        user_id=user['id'], 
        role=role, 
        psychologist_id=psychologist_id,
        user_email=user['email']
    )
    return success_response(
        data={"token": token, "user": user},
        message="Login successful"
    )

def validate_email(email):
    """Validate email format and length"""
    if not email or not isinstance(email, str):
        return False
    if len(email) > MAX_EMAIL_LENGTH:
        return False
    return bool(EMAIL_REGEX.match(email))

def validate_password(password):
    """Validate password strength and length"""
    if not password or not isinstance(password, str):
        return False, "Password is required"
    if len(password) < MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters long"
    if len(password) > MAX_PASSWORD_LENGTH:
        return False, f"Password must be less than {MAX_PASSWORD_LENGTH} characters"
    # Add more password strength requirements as needed
    return True, ""

def validate_username(username):
    """Validate username format and length"""
    if not username or not isinstance(username, str):
        return False, "Username is required"
    if len(username) < 3:
        return False, "Username must be at least 3 characters long"
    if len(username) > MAX_USERNAME_LENGTH:
        return False, f"Username must be less than {MAX_USERNAME_LENGTH} characters"
    # Add more username validation as needed
    return True, ""

def validate_registration_data(data):
    """Validate registration data and return (is_valid, error_message, role)"""
    # Check required fields
    required_fields = ['username', 'email', 'password']
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", None
    
    # Validate email
    if not validate_email(data['email']):
        return False, "Invalid email format", None
    
    # Validate password
    is_valid_pw, pw_error = validate_password(data['password'])
    if not is_valid_pw:
        return False, pw_error, None
    
    # Validate username
    is_valid_username, username_error = validate_username(data['username'])
    if not is_valid_username:
        return False, username_error, None
    
    # Handle psychologist registration
    role = 'user'
    if data.get('role') == 'psychologist':
        psychologist_code = data.get('psychologist_code')
        if not psychologist_code:
            return False, "Psychologist registration code is required", None
            
        # Verify psychologist code
        try:
            supabase = get_supabase_service_client()  # Use service client for code validation
            code_result = (
                supabase.table('psychologist_codes')
                .select('id, code, is_used, expires_at, is_active')
                .eq('code', psychologist_code)
                .eq('is_used', False)
                .gt('expires_at', datetime.datetime.utcnow().isoformat())
                .eq('is_active', True)
                .limit(1)
                .execute()
            )

            if not code_result.data:
                return False, "Invalid or expired psychologist code", None

            role = 'psychologist'
            
        except Exception as e:
            logger.error(f"Error verifying psychologist code: {str(e)}", exc_info=True)
            return False, "Error verifying registration code. Please try again.", None
    
    return True, "", role

def register_user(data):
    """Register a new user - Only validate and send OTP, don't store user data yet"""
    # Validate input data
    is_valid, error_message, role = validate_registration_data(data)
    if not is_valid:
        return jsonify({
            "success": False,
            "error": error_message,
            "code": "validation_error"
        }), 400

    # Normalize fields
    data['email'] = data['email'].strip().lower()
    data['username'] = data['username'].strip()

    # Check for existing users (both verified and unverified)
    try:
        supabase = get_supabase_client()
        
        # Check for users with same email - only block if verified
        email_check = supabase.table('users').select('id, is_verified').eq('email', data['email']).limit(1).execute()
        if email_check.data:
            user_record = email_check.data[0]
            logger.info(f"Found existing user for {data['email']}: is_verified={user_record.get('is_verified')}")
            
            if user_record.get('is_verified'):
                return jsonify({
                    "success": False,
                    "error": f"Email '{data['email']}' is already registered.",
                    "code": "duplicate_email"
                }), 409
            else:
                # Unverified user exists - delete the user record and allow re-registration
                logger.info(f"Deleting unverified user record for {data['email']}")
                try:
                    # Delete the unverified user record
                    supabase.table('users').delete().eq('id', user_record['id']).execute()
                    logger.info(f"Deleted unverified user record with ID: {user_record['id']}")
                except Exception as delete_error:
                    logger.error(f"Error deleting unverified user: {delete_error}")
                
                # Clean up old OTP codes
                supabase.table('otp_codes').delete().eq('email', data['email']).execute()
                # Clean up old cache files if they exist
                try:
                    import os
                    cache_dir = os.path.join(os.path.dirname(__file__), '..', 'temp_cache')
                    if os.path.exists(cache_dir):
                        for filename in os.listdir(cache_dir):
                            if filename.startswith(f"reg_{data['email'].replace('@', '_').replace('.', '_')}_"):
                                os.remove(os.path.join(cache_dir, filename))
                except Exception as cleanup_error:
                    logger.warning(f"Error cleaning up old cache files: {cleanup_error}")

        # Check for users with same username - only block if verified
        username_check = supabase.table('users').select('id, is_verified').eq('username', data['username']).limit(1).execute()
        if username_check.data:
            user_record = username_check.data[0]
            if user_record.get('is_verified'):
                return jsonify({
                    "success": False,
                    "error": f"Username '{data['username']}' is already taken.",
                    "code": "duplicate_username"
                }), 409
            
    except Exception as e:
        logger.error(f"Error during duplicate pre-check: {e}", exc_info=True)

    # Store registration data temporarily in OTP table with extended fields
    # Hash password for temporary storage
    hashed_pw = generate_password_hash(data['password'], method="pbkdf2:sha256", salt_length=16)
    
    # Generate OTP and store registration data separately
    try:
        supabase = get_supabase_client()
        otp_code = str(random.randint(100000, 999999))
        expires_at = (datetime.datetime.utcnow() + datetime.timedelta(minutes=10)).isoformat()
        
        # Clean up any existing OTP for this email
        supabase.table('otp_codes').delete().eq('email', data['email']).execute()
        
        # Store OTP without metadata (using existing table structure)
        otp_result = supabase.table('otp_codes').insert({
            'email': data['email'],
            'otp_code': otp_code,
            'expires_at': expires_at,
            'is_used': False
        }).execute()
        
        if not otp_result.data:
            raise DatabaseError("Failed to generate OTP.")
        
        # Store registration data in session/cache using email+otp as key
        # For now, we'll use a simple approach with a temporary table or store in memory
        # Create a simple registration cache using the OTP record ID
        otp_id = otp_result.data[0]['id']
        
        # Store registration data using a different approach
        # Since otp_code field is limited to 10 characters, we'll use the pending_registrations table
        import json
        registration_data = {
            "username": data['username'],
            "password_hash": hashed_pw,
            "role": role,
            "psychologist_code": data.get('psychologist_code') if role == 'psychologist' else None,
            "email": data['email'],
            "otp_code": otp_code,
            "expires_at": expires_at
        }
        
        # Store registration data in otp_codes table using a JSON approach in an unused field
        # We'll use a simple memory cache as backup since pending_registrations table doesn't exist
        try:
            # Store in memory cache as primary method
            if not hasattr(register_user, 'registration_cache'):
                register_user.registration_cache = {}
            
            cache_key = f"{data['email']}_{otp_code}"
            register_user.registration_cache[cache_key] = registration_data
            
            # Also try to store in a simple text file as backup persistence
            import os
            cache_dir = os.path.join(os.path.dirname(__file__), '..', 'temp_cache')
            os.makedirs(cache_dir, exist_ok=True)
            
            cache_file = os.path.join(cache_dir, f"reg_{data['email'].replace('@', '_').replace('.', '_')}_{otp_code}.json")
            with open(cache_file, 'w') as f:
                json.dump(registration_data, f)
                
            logger.info(f"Registration data stored in cache and file for {data['email']}")
                
        except Exception as e:
            logger.error(f"Error storing registration data: {e}")
            # Continue anyway - we'll handle this in verification
            pass
        
        # Send OTP via email
        try:
            send_email_otp(data['email'], otp_code)
            logger.info(f"Registration OTP sent to {data['email']}")
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return jsonify({
                "success": False,
                "error": "Failed to send verification email. Please try again.",
                "code": "email_error"
            }), 500
        
        return jsonify({
            "success": True,
            "message": "Registration initiated. Please check your email for verification code.",
            "code": "verification_required"
        }), 200
        
    except Exception as e:
        logger.error(f"Error during registration process: {e}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to process registration. Please try again."}), 500

def complete_registration(email, otp_code):
    """Complete registration by creating user from OTP metadata"""
    supabase = get_supabase_client()
    user = None
    
    try:
        # Get OTP record with registration metadata
        otp_result = supabase.table('otp_codes').select('*').eq('email', email).eq('otp_code', otp_code).eq('is_used', False).limit(1).execute()
        
        if otp_result.data:
            otp_entry = otp_result.data[0]
            metadata = otp_entry.get('metadata', {})
            
            if metadata and metadata.get('username'):
                # Create verified user record from metadata
                user_data = {
                    "username": metadata['username'],
                    "email": email,
                    "password_hash": metadata['password_hash'],
                    "role": metadata.get('role', 'user'),
                    "is_verified": True,  # User is now verified
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
                
                # Add psychologist code if applicable
                if metadata.get('psychologist_code'):
                    user_data['pending_psychologist_code'] = metadata['psychologist_code']
                
                # Insert into users table
                user_result = supabase.table('users').insert(user_data).execute()
                
                if user_result.data:
                    user = user_result.data[0]
                    logger.info(f"User {email} registration completed successfully")
                else:
                    logger.error(f"Failed to create user record for {email}")
                    raise ValidationError("Failed to complete registration")
            else:
                # No registration metadata found, check if user already exists
                user_service = UserService()
                try:
                    user = user_service.get_user_by_email(email)
                    if user and not user.get('is_verified'):
                        # Update existing user verification status
                        supabase.table('users').update({'is_verified': True}).eq('email', email).execute()
                        logger.info(f"Existing user {email} verified successfully")
                    elif user:
                        logger.info(f"User {email} already verified")
                except Exception as e:
                    logger.warning(f"No registration metadata or existing user found for {email}: {e}")
                    raise ValidationError("No pending registration found. Please register again.")
        else:
            logger.warning(f"No OTP record found for {email} with code {otp_code}")
            raise ValidationError("Invalid OTP or registration expired. Please register again.")
                
    except Exception as e:
        logger.error(f"Error completing registration for {email}: {e}")
        raise ValidationError("Failed to complete registration. Please try again.")

    return jsonify({
        "success": True,
        "message": "Registration completed successfully",
        "user": user
    }), 200

def handle_unverified_user(email):
    """Handle unverified user by resending OTP"""
    try:
        supabase = get_supabase_client()
        otp_code = str(random.randint(100000, 999999))
        expires_at = (datetime.datetime.utcnow() + datetime.timedelta(minutes=10)).isoformat()
        
        # Store OTP in database
        supabase.table('otp_codes').insert({
            'email': email,
            'otp_code': otp_code,
            'expires_at': expires_at,
            'is_used': False
        }).execute()
        
        # Send OTP via email (or mock for development)
        try:
            send_email_otp(email, otp_code)
            logger.info(f"OTP sent to {email}")
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            if current_app.config.get('DEBUG', False):
                logger.info(f"DEBUG OTP for {email}: {otp_code}")
        
        return jsonify({
            "success": True,
            "message": "Verification email resent. Please check your email.",
            "code": "verification_required"
        }), 200
        
    except Exception as e:
        logger.error(f"Error handling unverified user: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": "Failed to resend verification email",
            "code": "email_error"
        }), 500

def handle_otp_send(email):
    """Handle OTP generation and sending"""
    try:
        supabase = get_supabase_client()
        otp_code = str(random.randint(100000, 999999))
        expires_at = (datetime.datetime.utcnow() + datetime.timedelta(minutes=10)).isoformat()
        
        # Store OTP in database
        supabase.table('otp_codes').insert({
            'email': email,
            'otp_code': otp_code,
            'expires_at': expires_at,
            'is_used': False
        }).execute()
        
        # Send OTP via email (or mock for development)
        try:
            send_email_otp(email, otp_code)
            logger.info(f"OTP sent to {email}")
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            if current_app.config.get('DEBUG', False):
                logger.info(f"DEBUG OTP for {email}: {otp_code}")
        
        return jsonify({
            "success": True,
            "message": "Registration successful. Please check your email for verification.",
            "code": "verification_required"
        }), 201
        
    except Exception as e:
        logger.error(f"Error sending OTP: {str(e)}", exc_info=True)
        return jsonify({
            "success": False,
            "error": "Registration successful but failed to send verification email",
            "code": "email_error"
        }), 201  # Still return 201 as user was created




@with_error_handling
def get_user_by_phone(phone):
    """Get user by mobile number"""
    if not phone:
        raise ValidationError("Phone number is required")
    
    user_service = UserService()
    user = user_service.get_user_by_phone(phone)
    
    return success_response(data=user, message="User found")

def update_user(user_id, data):
    """Update user details"""
    try:
        supabase = get_supabase_client()
        # Only allow certain fields to be updated (align with schema)
        # Schema fields: username, email, password_hash, is_verified, role, updated_at
        allowed = ['email', 'password', 'is_verified', 'role', 'username']
        update_data = {k: v for k, v in data.items() if k in allowed}
        
        if not update_data:
            return jsonify({"error": "No valid fields to update"}), 400

        if 'password' in update_data:
            update_data['password_hash'] = generate_password_hash(
                update_data.pop('password'), method="pbkdf2:sha256", salt_length=16
            )
        
        update_data['updated_at'] = datetime.datetime.utcnow().isoformat()
        
        result = supabase.table('users').update(update_data).eq('id', user_id).execute()
        
        # The Supabase client raises an exception on error, so we check the data
        if not result.data:
            logger.error(f"Failed to update user {user_id}")
            return jsonify({"error": "Failed to update user"}), 400
            
        return jsonify({"message": "User updated successfully", "user": result.data[0]}), 200
    except Exception as e:
        logger.error(f"Error updating user {user_id}: {str(e)}", exc_info=True)
        return jsonify({"error": "An internal error occurred"}), 500


def delete_user(user_id):
    """Delete a user"""
    try:
        supabase = get_supabase_client()
        result = supabase.table('users').delete().eq('id', user_id).execute()
        
        if not result.data:
            logger.error(f"Failed to delete user {user_id} or user not found")
            return jsonify({"error": "User not found or could not be deleted"}), 404
            
        return jsonify({"message": "User deleted successfully"}), 200
    except Exception as e:
        logger.error(f"Error deleting user {user_id}: {str(e)}", exc_info=True)
        return jsonify({"error": "An internal error occurred"}), 500

@with_error_handling
def get_user_credits(user_id):
    """Get user credits safely"""
    if not user_id:
        raise ValidationError("User ID is required")
    
    user_service = UserService()
    credits = user_service.get_user_credits(user_id)
    
    return success_response(
        data={"user_id": user_id, "credits": credits},
        message="Credits retrieved successfully"
    )

@with_error_handling
def update_user_credits(user_id, credit_amount):
    """Update user credits by adding the specified amount"""
    if not user_id:
        raise ValidationError("User ID is required")
    
    if credit_amount is None:
        raise ValidationError("Credit amount is required")
    
    user_service = UserService()
    current_credits = user_service.get_user_credits(user_id)
    new_credits = user_service.update_user_credits(user_id, credit_amount)
    
    return success_response(
        data={
            "previous_credits": current_credits,
            "credit_change": credit_amount,
            "new_credits": new_credits
        },
        message="Credits updated successfully"
    )
