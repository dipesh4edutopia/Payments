"""
Premium Service for Psychology Booking System
Handles unified premium authentication for both license codes and Google Play purchases
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from supabase import Client

from ..config import get_supabase_client
from ..utils.error_handler import (
    NotFoundError, ValidationError, AuthenticationError, DatabaseError
)

logger = logging.getLogger(__name__)

class PremiumService:
    """Unified service for premium feature authentication and management"""
    
    def __init__(self, db_client: Optional[Client] = None):
        """Initialize PremiumService with optional database client"""
        self.db = db_client or get_supabase_client()
    
    def is_user_premium(self, user_id: int) -> Dict[str, Any]:
        """
        Check if user has premium access from any source (license codes or Google Play)
        Returns comprehensive premium status with conflict resolution
        """
        # Handle admin case
        if user_id == 0:
            return {
                "is_premium": True,
                "plan_type": "admin",
                "expiry_date": None,
                "source": "admin",
                "days_remaining": None
            }
        
        current_time = datetime.now(timezone.utc)
        
        # Get user email for license code lookup
        try:
            user_result = self.db.table('users').select('email, plan_type, expiry_date, purchase_token, product_id').eq('id', user_id).single().execute()
            if not user_result.data:
                return {"is_premium": False, "plan_type": None, "expiry_date": None, "source": None}
            
            user_data = user_result.data
            user_email = user_data.get('email')
        except Exception as e:
            logger.error(f"Error fetching user data for premium check: {e}")
            return {"is_premium": False, "plan_type": None, "expiry_date": None, "source": None}
        
        # Check Google Play premium status
        google_play_status = self._check_google_play_premium(user_data, current_time)
        
        # Check license code premium status
        license_status = self._check_license_premium(user_email, current_time)
        
        # Resolve conflicts and return unified status
        return self._resolve_premium_conflicts(google_play_status, license_status, user_id)
    
    def _check_google_play_premium(self, user_data: Dict, current_time: datetime) -> Optional[Dict[str, Any]]:
        """Check Google Play premium status"""
        try:
            plan_type = user_data.get('plan_type')
            expiry_date_str = user_data.get('expiry_date')
            purchase_token = user_data.get('purchase_token')
            product_id = user_data.get('product_id')
            
            # Only consider it Google Play if it has purchase indicators
            if plan_type and expiry_date_str and (purchase_token or product_id):
                expiry_date = datetime.fromisoformat(expiry_date_str.replace('Z', '+00:00'))
                if expiry_date > current_time:
                    days_remaining = (expiry_date - current_time).days
                    return {
                        "is_premium": True,
                        "plan_type": plan_type,
                        "expiry_date": expiry_date,
                        "source": "google_play",
                        "days_remaining": days_remaining
                    }
        except Exception as e:
            logger.error(f"Error checking Google Play premium: {e}")
        
        return None
    
    def _check_license_premium(self, user_email: str, current_time: datetime) -> Optional[Dict[str, Any]]:
        """Check license code premium status"""
        if not user_email:
            return None
        
        try:
            # Get the most recent active license for this user
            license_result = self.db.table('license_codes').select('*').eq('user_email', user_email).eq('used', True).order('valid_till', desc=True).limit(1).execute()
            
            if license_result.data:
                license_data = license_result.data[0]
                valid_till_str = license_data.get('valid_till')
                license_type = license_data.get('license_type', 'premium')
                
                if valid_till_str:
                    valid_till = datetime.fromisoformat(valid_till_str.replace('Z', '+00:00'))
                    if valid_till > current_time:
                        days_remaining = (valid_till - current_time).days
                        return {
                            "is_premium": True,
                            "plan_type": license_type,
                            "expiry_date": valid_till,
                            "source": "license",
                            "days_remaining": days_remaining,
                            "license_code": license_data.get('license_code')
                        }
        except Exception as e:
            logger.error(f"Error checking license premium for {user_email}: {e}")
        
        return None
    
    def _resolve_premium_conflicts(self, google_play_status: Optional[Dict], license_status: Optional[Dict], user_id: int) -> Dict[str, Any]:
        """Resolve conflicts when user has multiple premium sources"""
        
        if google_play_status and license_status:
            # Both sources active - choose the one with later expiry
            google_expiry = google_play_status["expiry_date"]
            license_expiry = license_status["expiry_date"]
            
            if license_expiry > google_expiry:
                logger.info(f"User {user_id} has both sources. Using license (expires {license_expiry})")
                return {
                    **license_status,
                    "expiry_date": license_expiry.isoformat(),
                    "conflict_resolved": "license_chosen_longer_validity"
                }
            else:
                logger.info(f"User {user_id} has both sources. Using Google Play (expires {google_expiry})")
                return {
                    **google_play_status,
                    "expiry_date": google_expiry.isoformat(),
                    "conflict_resolved": "google_play_chosen_longer_validity"
                }
        
        elif google_play_status:
            return {
                **google_play_status,
                "expiry_date": google_play_status["expiry_date"].isoformat()
            }
        
        elif license_status:
            return {
                **license_status,
                "expiry_date": license_status["expiry_date"].isoformat()
            }
        
        # No premium access
        return {
            "is_premium": False,
            "plan_type": None,
            "expiry_date": None,
            "source": None,
            "days_remaining": None
        }
    
    def redeem_license_code(self, user_id: int, license_code: str, user_email: str = None, user_role: str = None) -> Dict[str, Any]:
        """
        Redeem a license code for a user with proper conflict resolution
        Note: user_email and user_role should be passed from JWT token to avoid database lookup
        """
        try:
            # If user_email and user_role not provided, get from database (fallback)
            if not user_email or not user_role:
                user_result = self.db.table('users').select('email, role').eq('id', user_id).execute()
                if not user_result.data:
                    raise NotFoundError("User not found")
                
                user_email = user_result.data[0]['email']
                user_role = user_result.data[0]['role']
            
            # Validate and get license
            license_result = self.db.table('license_codes').select('*').eq('license_code', license_code).single().execute()
            if not license_result.data:
                raise ValidationError("Invalid license code")
            
            license_data = license_result.data
            
            # Check if license is already used
            if license_data.get('used'):
                raise ValidationError("License code has already been used")
            
            # Check authorization - admin or matching email
            license_email = license_data.get('user_email')
            if license_email and user_role != 'admin' and license_email != user_email:
                raise AuthenticationError("This license is assigned to a different email address")
            
            # Calculate validity period
            current_time = datetime.now(timezone.utc)
            validity_days = license_data.get('validity_days', 365)
            valid_till = current_time + timedelta(days=validity_days)
            
            # Update license as used
            license_update = {
                'used': True,
                'redeemed_time': current_time.isoformat(),
                'user_email': user_email,
                'valid_till': valid_till.isoformat()
            }
            
            self.db.table('license_codes').update(license_update).eq('license_code', license_code).execute()
            
            # Check for existing premium status and handle conflicts
            existing_premium = self.is_user_premium(user_id)
            
            # Update user premium status with conflict resolution
            user_update_data = {
                'plan_type': license_data.get('license_type', 'premium'),
                'expiry_date': valid_till.isoformat(),
                'validity_days': validity_days,
                'updated_at': current_time.isoformat()
            }
            
            # If user had Google Play premium, clear those fields to avoid confusion
            if existing_premium.get('source') == 'google_play':
                user_update_data.update({
                    'purchase_token': None,
                    'product_id': None
                })
                logger.info(f"Cleared Google Play data for user {user_id} due to license redemption")
            
            self.db.table('users').update(user_update_data).eq('id', user_id).execute()
            
            logger.info(f"License {license_code} redeemed successfully by user {user_id}")
            
            return {
                "success": True,
                "message": "License redeemed successfully",
                "license_type": license_data.get('license_type', 'premium'),
                "valid_until": valid_till.isoformat(),
                "days_granted": validity_days,
                "conflict_resolved": existing_premium.get('source') == 'google_play'
            }
            
        except Exception as e:
            logger.error(f"Error redeeming license {license_code} for user {user_id}: {e}")
            raise
    
    def validate_premium_access(self, user_id: int, required_plan: str = None) -> bool:
        """
        Validate if user has premium access, optionally checking for specific plan type
        """
        premium_status = self.is_user_premium(user_id)
        
        if not premium_status.get('is_premium'):
            return False
        
        if required_plan and premium_status.get('plan_type') != required_plan:
            return False
        
        return True
    
    def get_premium_features_for_user(self, user_id: int) -> Dict[str, Any]:
        """
        Get available premium features based on user's premium status
        """
        premium_status = self.is_user_premium(user_id)
        
        if not premium_status.get('is_premium'):
            return {
                "has_premium": False,
                "features": [],
                "plan_type": None
            }
        
        plan_type = premium_status.get('plan_type', 'premium')
        
        # Define features based on plan type
        features = {
            'premium': [
                'unlimited_bookings',
                'priority_support',
                'advanced_scheduling',
                'session_recordings'
            ],
            'ultra': [
                'unlimited_bookings',
                'priority_support',
                'advanced_scheduling',
                'session_recordings',
                'ai_insights',
                'custom_reports',
                'multi_therapist_access'
            ],
            'admin': ['all_features']
        }
        
        return {
            "has_premium": True,
            "plan_type": plan_type,
            "features": features.get(plan_type, features['premium']),
            "expiry_date": premium_status.get('expiry_date'),
            "days_remaining": premium_status.get('days_remaining'),
            "source": premium_status.get('source')
        }
