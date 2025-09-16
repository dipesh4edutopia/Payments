from flask import Blueprint, request, jsonify
from supabase import create_client, Client
import requests
import os
import logging
import json
from datetime import datetime, timezone
from googleapiclient import errors

# Configure logging for App Engine (stdout only)
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from src.config import get_supabase_client
from src.services.user_service import UserService
from src.utils.google_auth import get_google_access_token
from src.utils.error_handler import with_error_handling, ValidationError, success_response

premium_bp = Blueprint('premium', __name__)

class PremiumPurchaseValidator:
    """Handles purchase validation and acknowledgment with detailed logging."""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.PremiumPurchaseValidator")

GOOGLE_API_URL = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"

# This configuration maps your Google Play Product IDs to your internal plan details.
PLAN_CONFIG = {
    "premium_30_days": {"plan_type": "premium", "validity_days": 30},
    "premium_90_days": {"plan_type": "premium", "validity_days": 90},
    "ultra_30_days": {"plan_type": "ultra", "validity_days": 30},
    "ultra_365_days": {"plan_type": "ultra", "validity_days": 365},
}


@premium_bp.route("/api/verify_purchase", methods=["POST"])
@with_error_handling
def verify_purchase():
    """Verify a Google Play purchase and update user's premium status."""
    data = request.json
    user_id_str = data.get("user_id")
    purchase_token = data.get("purchaseToken")
    product_id = data.get("productId")
    plan_type = data.get("plan_type")
    validity_days = data.get("validity_days")

    # 1. Validate required parameters
    if not all([user_id_str, purchase_token, product_id]):
        raise ValidationError("user_id, purchaseToken, and productId are required.")

    # 2. Validate product ID and get plan details from backend configuration
    if product_id not in PLAN_CONFIG:
        raise ValidationError(f"Invalid productId: {product_id}", 400)

    # 3. Validate and convert user_id
    try:
        user_id = int(user_id_str)
    except (ValueError, TypeError):
        raise ValidationError("user_id must be a valid integer.")

    # 4. Get plan details from configuration
    plan_details = PLAN_CONFIG[product_id]
    plan_type = plan_details["plan_type"]
    validity_days = plan_details["validity_days"]

    # 5. Get Google API Access Token and package name
    google_access_token = get_google_access_token()
    if not google_access_token:
        raise ValidationError("Could not authenticate with Google. Check service account setup.", 500)
    
    package_name = os.getenv("GOOGLE_PLAY_PACKAGE_NAME")
    if not package_name:
        raise ValidationError("Google Play package name not configured.", 500)

    def diagnose_purchase_issues(self, package_name, product_id, purchase_token):
        """Check for common purchase validation issues."""
        issues = []
        
        if not purchase_token or len(purchase_token) < 20:
            issues.append("Invalid purchase token format")
            
        if not package_name or '.' not in package_name:
            issues.append("Invalid package name format")
            
        if not product_id or not isinstance(product_id, str):
            issues.append("Invalid product ID format")
            
        self.logger.debug(f"Diagnostic check found {len(issues)} issues")
        return issues
    
    def check_purchase_states(self, purchase_data):
        """Return human-readable purchase state information."""
        states = {
            'purchaseState': {
                0: 'Purchased',
                1: 'Canceled',
                2: 'Pending'
            },
            'acknowledgementState': {
                0: 'Not acknowledged',
                1: 'Acknowledged'
            },
            'consumptionState': {
                0: 'Not consumed',
                1: 'Consumed'
            }
        }
        
        state_info = {}
        for key, mapping in states.items():
            value = purchase_data.get(key, -1)
            state_info[key] = {
                'code': value,
                'description': mapping.get(value, f'Unknown ({value})')
            }
            
        self.logger.debug(f"Purchase states: {json.dumps(state_info, indent=2)}")
        return state_info

    def validate_and_acknowledge_purchase(self, package_name, product_id, purchase_token, user_id, google_access_token):
        """Validate and acknowledge a Google Play purchase with enhanced debugging."""
        self.logger.info(f"🔍 Starting purchase validation for user {user_id}")
        self.logger.debug(f"Package: {package_name}, Product: {product_id}")
        self.logger.debug(f"Token: {purchase_token[:20]}...")
        
        # Step 1: Basic validation
        issues = self.diagnose_purchase_issues(package_name, product_id, purchase_token)
        if issues:
            error_msg = f"Validation failed: {', '.join(issues)}"
            self.logger.error(error_msg)
            return {
                'valid': False,
                'status': 'invalid_input',
                'issues': issues,
                'message': error_msg
            }
            
        try:
            # Step 2: Validate purchase with Google Play
            url = f"{GOOGLE_API_URL}/{package_name}/purchases/products/{product_id}/tokens/{purchase_token}"
            headers = {"Authorization": f"Bearer {google_access_token}"}
            
            self.logger.debug(f"Sending validation request to: {url}")
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()
            
            result = resp.json()
            self.logger.debug(f"Raw API response: {json.dumps(result, indent=2)}")
            
            # Step 3: Check purchase states
            state_info = self.check_purchase_states(result)
            purchase_state = state_info['purchaseState']['code']
            
            if purchase_state != 0:  # If not purchased
                error_msg = f"Purchase not completed. State: {state_info['purchaseState']['description']}"
                self.logger.warning(error_msg)
                return {
                    'valid': False, 
                    'status': 'purchase_not_completed',
                    'purchase_state': purchase_state,
                    'state_info': state_info,
                    'message': error_msg
                }
                
            # Step 4: Acknowledge purchase
            ack_url = f"{GOOGLE_API_URL}/{package_name}/purchases/products/{product_id}/tokens/{purchase_token}:acknowledge"
            ack_headers = {
                "Authorization": f"Bearer {google_access_token}",
                "Content-Type": "application/json"
            }
            ack_data = {"developerPayload": f"user_id={user_id}"}
            
            self.logger.debug("Sending acknowledgment request...")
            ack_resp = requests.post(ack_url, headers=ack_headers, json=ack_data, timeout=10)
            ack_resp.raise_for_status()
            
            self.logger.info(f"✅ Purchase validated and acknowledged for user {user_id}")
            
            return {
                'valid': True,
                'acknowledged': True,
                'purchase_time': result.get('purchaseTimeMillis'),
                'order_id': result.get('orderId'),
                'expiry_time': result.get('expiryTimeMillis'),
                'purchase_state': purchase_state,
                'state_info': state_info
            }
            
        except requests.exceptions.Timeout:
            error_msg = "Request to Google Play API timed out"
            self.logger.error(error_msg)
            return {
                'valid': False,
                'status': 'timeout',
                'message': error_msg
            }
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP Error: {e.response.status_code}"
            self.logger.error(f"{error_msg} - {e.response.text}")
            return {
                'valid': False,
                'status': 'http_error',
                'http_status': e.response.status_code,
                'message': error_msg,
                'response': e.response.text[:500]  # Truncate long responses
            }
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            self.logger.exception(error_msg)
            return {
                'valid': False,
                'status': 'error',
                'message': error_msg,
                'error_type': type(e).__name__
            }

    # 6. Initialize purchase validator and execute validation
    purchase_validator = PremiumPurchaseValidator()
    validation_result = purchase_validator.validate_and_acknowledge_purchase(
        package_name, product_id, purchase_token, user_id, google_access_token
    )
    
    # Log the validation result (without sensitive data)
    log_result = validation_result.copy()
    if 'response' in log_result:
        log_result['response'] = '...truncated...'
    logger.info(f"Purchase validation result: {json.dumps(log_result, indent=2)}")
    
    if not validation_result.get('valid'):
        return jsonify({
            'status': 'error',
            'code': validation_result.get('status', 'validation_failed'),
            'message': validation_result.get('message', 'Purchase validation failed'),
            'details': {k: v for k, v in validation_result.items() 
                      if k not in ('valid', 'status', 'message')}
        }), 400
        
    result = validation_result

    # 7. Process the valid purchase
    expiry_time_millis = result.get("expiryTimeMillis")
    if not expiry_time_millis:
        logger.error(f"No expiry time found in purchase for user {user_id}")
        return jsonify({"status": "failed", "message": "Invalid purchase data: missing expiry time"}), 400

    try:
        # Convert expiry time from milliseconds to a timezone-aware datetime object
        expiry_date = datetime.fromtimestamp(int(expiry_time_millis) / 1000, tz=timezone.utc)
        purchase_time = datetime.fromtimestamp(int(result.get("purchaseTimeMillis", 0)) / 1000, tz=timezone.utc)

        # 8. Get user email for unified tracking
        supabase = get_supabase_client()
        user_response = supabase.table('users').select('email').eq('id', user_id).execute()
        if not user_response.data:
            logger.error(f"User {user_id} not found")
            return jsonify({"status": "failed", "message": "User not found"}), 404
        
        user_email = user_response.data[0]['email']

        # 9. Clear any existing premium status from other sources to avoid conflicts
        # Clear any existing license codes for this user
        try:
            supabase.table('license_codes').update({
                'used': False,
                'user_email': None,
                'redeemed_time': None,
                'last_login': None,
                'valid_till': None
            }).eq('user_email', user_email).eq('used', True).execute()
            logger.info(f"Cleared existing license codes for user {user_email}")
        except Exception as e:
            logger.warning(f"Could not clear existing license codes: {e}")

        # 10. Update users table with purchase details
        update_data = {
            "plan_type": plan_type,
            "validity_days": validity_days,
            "expiry_date": expiry_date.isoformat(),
            "purchase_token": purchase_token,
            "product_id": product_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Execute the update
        update_result = supabase.table("users").update(update_data).eq("id", user_id).execute()
        
        if hasattr(update_result, 'data') and update_result.data:
            logger.info(f"Successfully updated premium status for user {user_id} via Google Play purchase.")
            return success_response(data={
                "status": "success",
                "plan_type": plan_type,
                "expiry_date": expiry_date.isoformat(),
                "order_id": result.get("orderId"),
                "purchase_time": purchase_time.isoformat(),
                "source": "google_play"
            })
        else:
            logger.error(f"Supabase update failed for user {user_id}. No data returned.")
            return jsonify({"status": "failed", "message": "Failed to update user record"}), 500
            
    except Exception as e:
        logger.error(f"Error processing purchase for user {user_id}: {str(e)}")
        return jsonify({"status": "error", "message": "Failed to process purchase"}), 500

@premium_bp.route("/api/check_premium/<int:user_id>", methods=["GET"])
@with_error_handling
def check_premium(user_id):
    """Check if a user has an active premium subscription."""
    user_service = UserService()
    premium_status = user_service.is_user_premium(user_id)
    return success_response(data=premium_status)
