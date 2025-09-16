from flask import Blueprint, request, jsonify
from src.services.user_service import UserService
from src.services.premium_service import PremiumService
from src.utils.error_handler import success_response
from src.LicenseController import (
    create_multiple_licenses,
    create_single_license,
    redeem_license,
    check_license_validity,
    get_license_details,
    get_all_licenses
)
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required

license_bp = Blueprint('license', __name__)

@license_bp.route('/api/license/create-licenses', methods=['POST'])
@authenticate_jwt_user
@role_required('admin')
def create_licenses_route():
    """Create multiple licenses (admin only)"""
    return create_multiple_licenses()

@license_bp.route('/api/license/create-license', methods=['POST'])
@authenticate_jwt_user
@role_required('admin')
def create_license_route():
    """Create single license (admin only)"""
    return create_single_license()

@license_bp.route('/api/license/redeem', methods=['POST'])
@authenticate_jwt_user
def redeem_license_route():
    """Redeem a license code"""
    return redeem_license()

@license_bp.route('/api/license/check-validity', methods=['GET'])
@authenticate_jwt_user
def check_validity_route():
    """Check the authenticated user's premium status from any source."""
    user = getattr(request, 'user', {})
    user_id = user.get('id') or user.get('userId') or user.get('user_id')
    
    if user_id is None:
        return jsonify({"success": False, "message": "User not authenticated", "debug": f"user object: {user}"}), 401

    premium_service = PremiumService()
    premium_status = premium_service.is_user_premium(user_id)
    return success_response(data=premium_status)

@license_bp.route('/api/license/details/<license_code>', methods=['GET'])
@authenticate_jwt_user
@role_required('admin')
def get_details_route(license_code):
    """Get license details by code (admin only)"""
    return get_license_details(license_code)

@license_bp.route('/api/licenses', methods=['GET'])
@authenticate_jwt_user
@role_required('admin')
def get_licenses_route():
    """Get all licenses (admin only, with filters)"""
    return get_all_licenses()