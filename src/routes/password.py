from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta, timezone
import random
import logging
from werkzeug.security import generate_password_hash

from src.config import get_supabase_client
from src.utils.error_handler import with_error_handling, ValidationError, success_response
from src.routes.otp import send_email_otp

logger = logging.getLogger(__name__)
password_bp = Blueprint('password', __name__)

@password_bp.route('/api/password/forgot', methods=['POST'])
@with_error_handling
def forgot_password():
    """Request a password reset OTP. Always returns 200 to avoid email enumeration."""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")

    email = (data.get('email') or '').strip().lower()
    if not email:
        raise ValidationError("Email is required")

    supabase = get_supabase_client()

    # Check if user exists (do not leak this info in response)
    try:
        user = supabase.table('users').select('id, email').eq('email', email).limit(1).execute()
        user_exists = bool(user.data)
    except Exception as e:
        logger.warning(f"Error checking user existence during forgot password for {email}: {e}")
        user_exists = False

    # Only generate OTP if user exists
    if user_exists:
        try:
            otp_code = str(random.randint(100000, 999999))
            expires_at = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
            supabase.table('otp_codes').insert({
                'email': email,
                'otp_code': otp_code,
                'expires_at': expires_at,
                'is_used': False
            }).execute()

            try:
                send_email_otp(email, otp_code)
                logger.info(f"Password reset OTP email sent to {email}")
            except Exception as e:
                logger.error(f"Failed to send password reset OTP email: {e}")
                # Intentionally do not fail the response to avoid enumeration
        except Exception as e:
            logger.error(f"Failed to create password reset OTP: {e}")
            # Do not leak errors; still return 200

    return success_response(message="If an account exists for this email, an OTP has been sent.")


@password_bp.route('/api/password/reset', methods=['POST'])
@with_error_handling
def reset_password():
    """Reset password using a valid OTP."""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")

    email = (data.get('email') or '').strip().lower()
    otp_code = (data.get('otp_code') or '').strip()
    new_password = data.get('new_password')

    if not email or not otp_code or not new_password:
        raise ValidationError("Email, OTP code, and new_password are required")

    supabase = get_supabase_client()

    # 1) Validate OTP (unused and not expired)
    result = supabase.table('otp_codes').select('*').eq('email', email).eq('otp_code', otp_code).eq('is_used', False).order('created_at', desc=True).limit(1).execute()
    if not result.data:
        raise ValidationError("Invalid or expired OTP")

    otp_entry = result.data[0]

    # Check expiration
    try:
        expires_at_raw = otp_entry.get('expires_at')
        expires_at_str = (expires_at_raw or '').replace('Z', '+00:00')
        expires_at = datetime.fromisoformat(expires_at_str)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise ValidationError("OTP expired")
    except (ValueError, KeyError):
        raise ValidationError("Invalid OTP data")

    # 2) Update user's password (PBKDF2-SHA256)
    try:
        hashed_pw = generate_password_hash(new_password, method="pbkdf2:sha256", salt_length=16)
        update_resp = supabase.table('users').update({
            'password_hash': hashed_pw,
            'updated_at': datetime.utcnow().isoformat()
        }).eq('email', email).execute()
        if not update_resp.data:
            raise ValidationError("User not found for this email")
    except Exception as e:
        logger.error(f"Failed to update password for {email}: {e}")
        raise ValidationError("Failed to reset password")

    # 3) Mark OTP as used
    try:
        supabase.table('otp_codes').update({'is_used': True}).eq('id', otp_entry['id']).execute()
    except Exception as e:
        logger.warning(f"Failed to mark OTP used for {email}: {e}")

    return success_response(message="Password has been reset successfully. You can now log in.")
