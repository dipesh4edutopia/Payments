"""
Premium Utilities for Psychology Booking System
Helper functions for premium feature management
"""

import logging
from typing import Dict, Any, List
from datetime import datetime, timezone

from ..services.premium_service import PremiumService

logger = logging.getLogger(__name__)

def get_user_premium_summary(user_id: int) -> Dict[str, Any]:
    """
    Get a comprehensive premium summary for a user
    """
    try:
        premium_service = PremiumService()
        premium_status = premium_service.is_user_premium(user_id)
        premium_features = premium_service.get_premium_features_for_user(user_id)
        
        if not premium_status.get('is_premium'):
            return {
                "is_premium": False,
                "message": "No premium access",
                "upgrade_options": [
                    {"type": "license_code", "description": "Redeem a license code"},
                    {"type": "google_play", "description": "Purchase via Google Play Store"}
                ]
            }
        
        # Calculate days remaining
        expiry_date_str = premium_status.get('expiry_date')
        days_remaining = None
        if expiry_date_str:
            try:
                expiry_date = datetime.fromisoformat(expiry_date_str.replace('Z', '+00:00'))
                current_time = datetime.now(timezone.utc)
                days_remaining = (expiry_date - current_time).days
            except Exception as e:
                logger.error(f"Error calculating days remaining: {e}")
        
        return {
            "is_premium": True,
            "plan_type": premium_status.get('plan_type'),
            "source": premium_status.get('source'),
            "expiry_date": expiry_date_str,
            "days_remaining": days_remaining,
            "features": premium_features.get('features', []),
            "conflict_resolved": premium_status.get('conflict_resolved'),
            "status_message": f"Premium {premium_status.get('plan_type')} active until {expiry_date_str}"
        }
        
    except Exception as e:
        logger.error(f"Error getting premium summary for user {user_id}: {e}")
        return {
            "is_premium": False,
            "error": "Unable to check premium status",
            "message": str(e)
        }

def check_feature_access(user_id: int, feature: str) -> Dict[str, Any]:
    """
    Check if user has access to a specific premium feature
    """
    try:
        premium_service = PremiumService()
        features = premium_service.get_premium_features_for_user(user_id)
        
        has_access = features.get('has_premium', False) and feature in features.get('features', [])
        
        return {
            "has_access": has_access,
            "feature": feature,
            "user_plan": features.get('plan_type'),
            "all_features": features.get('features', []),
            "message": f"Access {'granted' if has_access else 'denied'} for feature: {feature}"
        }
        
    except Exception as e:
        logger.error(f"Error checking feature access for user {user_id}, feature {feature}: {e}")
        return {
            "has_access": False,
            "error": str(e),
            "message": "Unable to check feature access"
        }

def get_upgrade_recommendations(user_id: int) -> Dict[str, Any]:
    """
    Get upgrade recommendations based on current premium status
    """
    try:
        premium_service = PremiumService()
        premium_status = premium_service.is_user_premium(user_id)
        
        if not premium_status.get('is_premium'):
            return {
                "current_plan": None,
                "recommendations": [
                    {
                        "plan": "premium",
                        "benefits": [
                            "Unlimited bookings",
                            "Priority support",
                            "Advanced scheduling",
                            "Session recordings"
                        ],
                        "acquisition_methods": ["license_code", "google_play"]
                    },
                    {
                        "plan": "ultra",
                        "benefits": [
                            "All premium features",
                            "AI insights",
                            "Custom reports",
                            "Multi-therapist access"
                        ],
                        "acquisition_methods": ["license_code", "google_play"]
                    }
                ]
            }
        
        current_plan = premium_status.get('plan_type')
        
        if current_plan == 'premium':
            return {
                "current_plan": "premium",
                "recommendations": [
                    {
                        "plan": "ultra",
                        "benefits": [
                            "AI insights",
                            "Custom reports", 
                            "Multi-therapist access"
                        ],
                        "acquisition_methods": ["license_code", "google_play"]
                    }
                ]
            }
        
        # User already has ultra or admin
        return {
            "current_plan": current_plan,
            "recommendations": [],
            "message": "You have the highest available plan"
        }
        
    except Exception as e:
        logger.error(f"Error getting upgrade recommendations for user {user_id}: {e}")
        return {
            "error": str(e),
            "message": "Unable to get upgrade recommendations"
        }

def validate_license_redemption_eligibility(user_id: int, license_code: str) -> Dict[str, Any]:
    """
    Validate if a user can redeem a specific license code
    """
    try:
        premium_service = PremiumService()
        
        # Check current premium status
        current_status = premium_service.is_user_premium(user_id)
        
        # Get license details (this would need to be implemented in PremiumService)
        # For now, we'll do a basic check
        
        result = {
            "can_redeem": True,
            "warnings": [],
            "current_premium": current_status.get('is_premium', False)
        }
        
        if current_status.get('is_premium'):
            if current_status.get('source') == 'google_play':
                result["warnings"].append(
                    "You have an active Google Play subscription. Redeeming this license will override it."
                )
            elif current_status.get('source') == 'license':
                result["warnings"].append(
                    "You already have an active license. This new license will replace it."
                )
        
        return result
        
    except Exception as e:
        logger.error(f"Error validating license redemption for user {user_id}: {e}")
        return {
            "can_redeem": False,
            "error": str(e),
            "message": "Unable to validate license redemption eligibility"
        }

def format_premium_response(premium_status: Dict[str, Any]) -> Dict[str, Any]:
    """
    Format premium status for API responses
    """
    try:
        if not premium_status.get('is_premium'):
            return {
                "premium": False,
                "plan": None,
                "message": "No premium access"
            }
        
        expiry_date = premium_status.get('expiry_date')
        days_remaining = premium_status.get('days_remaining')
        
        formatted = {
            "premium": True,
            "plan": premium_status.get('plan_type'),
            "source": premium_status.get('source'),
            "expires": expiry_date,
            "days_left": days_remaining
        }
        
        if premium_status.get('conflict_resolved'):
            formatted["note"] = "Multiple premium sources detected - using the one with longer validity"
        
        return formatted
        
    except Exception as e:
        logger.error(f"Error formatting premium response: {e}")
        return {
            "premium": False,
            "error": "Unable to format premium status"
        }
