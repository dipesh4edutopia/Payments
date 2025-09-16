from flask import Blueprint, request, jsonify
from src.config import get_supabase_client, get_supabase_service_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response
from src.services.user_service import UserService
from src.authMiddleware import authenticate_jwt, role_required
from datetime import datetime, timedelta, timezone
import random
import smtplib
from email.mime.text import MIMEText
import ssl
import logging

logger = logging.getLogger(__name__)
otp_bp = Blueprint('otp', __name__)


def send_email_otp(email, otp_code):
    """Send OTP via email using configured SMTP settings"""
    if not settings.smtp_server:
        logger.warning("SMTP not configured, skipping email send")
        return
    
    from_addr = settings.smtp_from or settings.smtp_username or 'noreply@example.com'
    msg = MIMEText(f"Your OTP code is: {otp_code}")
    msg['Subject'] = "Your OTP Code"
    msg['From'] = from_addr
    msg['To'] = email
    
    try:
        with smtplib.SMTP(settings.smtp_server, settings.smtp_port, timeout=30) as server:
            # Greet server
            try:
                server.ehlo()
            except Exception:
                pass
            # Upgrade to TLS if configured (Gmail requires STARTTLS on 587)
            if settings.smtp_use_tls:
                context = ssl.create_default_context()
                server.starttls(context=context)
                try:
                    server.ehlo()
                except Exception:
                    pass
            # Authenticate if credentials provided
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            # Explicitly send using from/to
            server.sendmail(from_addr, [email], msg.as_string())
        logger.info(f"OTP email sent successfully to {email}")
    except Exception as e:
        logger.error(f"Failed to send OTP email to {email}: {e}")
        raise

@otp_bp.route('/api/otp/send', methods=['POST'])
@with_error_handling
def send_otp():
    """Send OTP to user's email"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    email = data.get('email', '').strip().lower()
    if not email:
        raise ValidationError("Email is required")
    
    # Generate OTP
    otp_code = str(random.randint(100000, 999999))
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    
    # Store OTP in database
    supabase = get_supabase_client()
    result = supabase.table('otp_codes').insert({
        'email': email,
        'otp_code': otp_code,
        'expires_at': expires_at,
        'is_used': False
    }).execute()
    
    if not result.data:
        raise ValidationError("Failed to generate OTP")
    
    # Send OTP via email
    try:
        send_email_otp(email, otp_code)
    except Exception as e:
        logger.error(f"Failed to send OTP email: {e}")
        raise ValidationError("Failed to send OTP email")
    
    return success_response(
        message="OTP sent to your email",
        data={"email": email}
    )

@otp_bp.route('/api/otp/verify', methods=['POST'])
@with_error_handling
def verify_otp():
    """Verify OTP and mark user as verified"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    email = data.get('email', '').strip().lower()
    otp_code = data.get('otp_code', '').strip()
    
    if not email or not otp_code:
        raise ValidationError("Email and OTP code are required")
    
    supabase = get_supabase_client()
    
    # Find valid OTP
    result = supabase.table('otp_codes').select('*').eq('email', email).eq('otp_code', otp_code).eq('is_used', False).execute()
    
    if not result.data:
        raise ValidationError("Invalid or expired OTP")
    
    otp_entry = result.data[0]
    
    # Check expiration (ensure timezone-aware parsing)
    try:
        expires_at_raw = otp_entry['expires_at']
        
        # Handle different datetime formats from Supabase
        if isinstance(expires_at_raw, str):
            # Clean up the timestamp string
            expires_at_str = expires_at_raw.replace('Z', '+00:00')
            # Handle microseconds with more than 6 digits
            if '.' in expires_at_str and '+' in expires_at_str:
                datetime_part, tz_part = expires_at_str.rsplit('+', 1)
                if '.' in datetime_part:
                    base_part, microsec_part = datetime_part.split('.')
                    # Truncate microseconds to 6 digits
                    microsec_part = microsec_part[:6].ljust(6, '0')
                    expires_at_str = f"{base_part}.{microsec_part}+{tz_part}"
            
            expires_at = datetime.fromisoformat(expires_at_str)
        else:
            # Handle datetime object directly
            expires_at = expires_at_raw
            
        # If parsed datetime is naive (no tzinfo), assume UTC
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
            
        if expires_at < datetime.now(timezone.utc):
            raise ValidationError("OTP expired")
    except (ValueError, KeyError) as e:
        logger.error(f"Error parsing OTP expiration date: {e}")
        raise ValidationError("Invalid OTP data")
    
    # Mark OTP as used
    supabase.table('otp_codes').update({'is_used': True}).eq('id', otp_entry['id']).execute()

    # Complete registration by creating user from registration data or verify existing user
    user = None
    try:
        # Get registration data from memory cache and file backup
        from src.userController import register_user
        import json
        import os
        
        registration_data = None
        cache_key = f"{email}_{otp_code}"
        
        # Try memory cache first
        if hasattr(register_user, 'registration_cache') and cache_key in register_user.registration_cache:
            registration_data = register_user.registration_cache[cache_key]
            logger.info(f"Found registration data in memory cache for {email}")
        else:
            # Try file backup
            try:
                cache_dir = os.path.join(os.path.dirname(__file__), '..', 'temp_cache')
                cache_file = os.path.join(cache_dir, f"reg_{email.replace('@', '_').replace('.', '_')}_{otp_code}.json")
                
                if os.path.exists(cache_file):
                    with open(cache_file, 'r') as f:
                        registration_data = json.load(f)
                    logger.info(f"Found registration data in file backup for {email}")
                else:
                    logger.info(f"No registration data found for {email} with OTP {otp_code}")
            except Exception as e:
                logger.error(f"Error reading registration data from file: {e}")
                logger.info(f"No registration data found for {email} with OTP {otp_code}")
        
        if registration_data:
            # This is a new registration - create user from cached data
            logger.info(f"Found registration data for {email}, creating user account")
            user_data = {
                "username": registration_data['username'],
                "email": email,
                "password_hash": registration_data['password_hash'],
                "role": registration_data.get('role', 'user'),
                "is_verified": True,  # User is now verified
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Add psychologist code if applicable
            if registration_data.get('psychologist_code'):
                user_data['pending_psychologist_code'] = registration_data['psychologist_code']
            
            logger.info(f"Inserting user data: {user_data}")
            
            # Insert into users table
            try:
                user_result = supabase.table('users').insert(user_data).execute()
                
                if user_result.data:
                    user = user_result.data[0]
                    # Clean up registration data from cache and file
                    try:
                        if hasattr(register_user, 'registration_cache') and cache_key in register_user.registration_cache:
                            del register_user.registration_cache[cache_key]
                        
                        # Clean up file backup
                        cache_dir = os.path.join(os.path.dirname(__file__), '..', 'temp_cache')
                        cache_file = os.path.join(cache_dir, f"reg_{email.replace('@', '_').replace('.', '_')}_{otp_code}.json")
                        if os.path.exists(cache_file):
                            os.remove(cache_file)
                    except Exception as cleanup_error:
                        logger.warning(f"Error cleaning up registration data: {cleanup_error}")
                    
                    logger.info(f"New user {email} registration completed successfully with ID: {user.get('id')}")
                else:
                    logger.error(f"Failed to create user record for {email} - no data returned")
                    raise ValidationError("Failed to complete registration")
            except Exception as db_error:
                logger.error(f"Database error creating user {email}: {str(db_error)}")
                raise ValidationError(f"Failed to create user account: {str(db_error)}")
        else:
            # No registration data found - check if this is verification for existing user
            logger.info(f"No registration data found for {email}, checking for existing user")
            user_service = UserService()
            try:
                user = user_service.get_user_by_email(email)
                if user and not user.get('is_verified'):
                    # Update existing user verification status
                    supabase.table('users').update({'is_verified': True}).eq('email', email).execute()
                    logger.info(f"Existing user {email} verified successfully")
                elif user:
                    logger.info(f"User {email} already verified")
                else:
                    logger.warning(f"No user found for {email} and no registration data")
                    raise ValidationError("No pending registration found. Please register again.")
            except Exception as e:
                logger.warning(f"Error finding user for {email}: {e}")
                raise ValidationError("No pending registration found. Please register again.")
    except Exception as e:
        logger.error(f"Error completing registration for {email}: {e}")
        raise ValidationError("Failed to complete registration. Please try again.")

    # If the verified user is a psychologist, consume pending code and create a psychologists row
    try:
        if user and user.get('role') == 'psychologist':
            sbs = get_supabase_service_client()

            # 1) Get the user's pending code
            try:
                urow = sbs.table('users').select('id, pending_psychologist_code, username, role').eq('email', email).single().execute()
                pending_code = (urow.data or {}).get('pending_psychologist_code') if urow else None
            except Exception as ue:
                logger.error(f"Failed to read pending code for {email}: {ue}")
                pending_code = None

            # 2) If we have a pending code, validate and consume it
            now_iso = datetime.now(timezone.utc).isoformat()
            if pending_code:
                valid = sbs.table('psychologist_codes') \
                    .select('*') \
                    .eq('code', pending_code) \
                    .eq('is_used', False) \
                    .eq('is_active', True) \
                    .gt('expires_at', now_iso) \
                    .single() \
                    .execute()
                if valid.data:
                    try:
                        # Determine a reasonable name for the psychologist to satisfy DB constraint
                        psy_name = (user.get('username') or email.split('@')[0]) if user else email.split('@')[0]
                        sbs.table('psychologist_codes').update({
                            'is_used': True,
                            'used_at': now_iso,
                            # Avoid writing integer users.id to UUID column; leave null or align schema separately
                            'used_by_user_id': None,
                            'psychologist_email': email,
                            'psychologist_name': psy_name
                        }).eq('code', pending_code).execute()
                        # clear pending code on user
                        sbs.table('users').update({'pending_psychologist_code': None}).eq('id', user.get('id')).execute()
                        logger.info(f"Consumed pending psychologist code {pending_code} for {email}")
                    except Exception as ce:
                        logger.error(f"Failed to consume pending code for {email}: {ce}")
                else:
                    logger.warning(f"Pending psychologist code invalid/expired for {email}: {pending_code}")
            else:
                # If no pending code, check if already consumed by this user/email (not fatal if none)
                already_consumed = sbs.table('psychologist_codes') \
                    .select('code') \
                    .eq('used_by_user_id', user.get('id')) \
                    .eq('is_used', True) \
                    .limit(1) \
                    .execute()
                if not already_consumed.data:
                    logger.warning(f"No pending or consumed code found for verified psychologist user {email}")

            # 2) Create a psychologists row if missing (link account to practitioner profile)
            # Some flows require psychologist records to exist for availability/booking.
            existing_psy = sbs.table('psychologists').select('id').eq('user_id', str(user.get('id'))).limit(1).execute()
            if not existing_psy.data:
                # Minimal payload; many fields are optional. Use username as name if available.
                psy_payload = {
                    'user_id': str(user.get('id')),
                    'name': user.get('username') or email.split('@')[0]
                }
                try:
                    sbs.table('psychologists').insert(psy_payload).execute()
                    logger.info(f"Created psychologists profile for user {email} (id={user.get('id')})")
                except Exception as ie:
                    logger.warning(f"Could not auto-create psychologists profile for user {email}: {ie}")
    except Exception as e:
        logger.error(f"Post-OTP psychologist setup failed for {email}: {e}")
    
    return success_response(
        message="OTP verified. Registration complete. You can now log in.",
        data={"email": email, "verified": True}
    )

@otp_bp.route('/api/admin/otp/get', methods=['POST'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def get_user_otp():
    """Admin endpoint to retrieve OTP for a user when email delivery fails"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    email = data.get('email', '').strip().lower()
    if not email:
        raise ValidationError("Email is required")
    
    supabase = get_supabase_service_client()  # Use service client for admin operations
    
    # Get the latest unused OTP for this email
    result = supabase.table('otp_codes').select('*').eq('email', email).eq('is_used', False).order('created_at', desc=True).limit(1).execute()
    
    if not result.data:
        raise ValidationError("No active OTP found for this email")
    
    otp_entry = result.data[0]
    
    # Check if OTP is still valid (timezone-aware)
    try:
        expires_at_raw = otp_entry['expires_at']
        expires_at_str = (expires_at_raw or '').replace('Z', '+00:00')
        expires_at = datetime.fromisoformat(expires_at_str)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise ValidationError("OTP has expired. Please request a new one.")
    except (ValueError, KeyError):
        raise ValidationError("Invalid OTP data")
    
    logger.info(f"Admin retrieved OTP for {email}")
    
    return success_response(
        data={
            "email": email,
            "otp_code": otp_entry['otp_code'],
            "expires_at": otp_entry['expires_at'],
            "created_at": otp_entry['created_at']
        },
        message=f"OTP retrieved for {email}"
    )

@otp_bp.route('/api/admin/otp/resend', methods=['POST'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def admin_resend_otp():
    """Admin endpoint to generate and send a new OTP for a user"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    email = data.get('email', '').strip().lower()
    if not email:
        raise ValidationError("Email is required")
    
    # Generate new OTP
    otp_code = str(random.randint(100000, 999999))
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    
    # Store OTP in database
    supabase = get_supabase_service_client()
    result = supabase.table('otp_codes').insert({
        'email': email,
        'otp_code': otp_code,
        'expires_at': expires_at,
        'is_used': False
    }).execute()
    
    if not result.data:
        raise ValidationError("Failed to generate OTP")
    
    # Try to send OTP via email
    email_sent = False
    try:
        send_email_otp(email, otp_code)
        email_sent = True
        logger.info(f"Admin resent OTP email to {email}")
    except Exception as e:
        logger.warning(f"Admin OTP email failed for {email}: {e}")
    
    return success_response(
        data={
            "email": email,
            "otp_code": otp_code if not email_sent else None,  # Only show OTP if email failed
            "email_sent": email_sent,
            "expires_in_minutes": 10
        },
        message=f"New OTP generated for {email}. {'Email sent successfully.' if email_sent else 'Email failed - OTP provided in response.'}"
    )