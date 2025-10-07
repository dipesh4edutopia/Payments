from flask import Blueprint, request
from src.availabilityController import (
    create_availability, get_availability_by_psychologist, update_availability_status, delete_availability,
    create_availability_slots_for_all_psychologists,
    get_availability_for_psychologist,
    toggle_availability_full_day, toggle_availability_segment, toggle_availability_slot,
    get_psychologist_breaks, add_psychologist_break, delete_psychologist_break,
    daily_maintain_60_day_rolling_window
)
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required

availability_bp = Blueprint('availability', __name__)

@availability_bp.route('/api/availability', methods=['POST'])
@authenticate_jwt_user
@role_required('psychologist')
def create():
    """Create availability slot (psychologist only)"""
    return create_availability()

@availability_bp.route('/api/availability/<psychologist_id>', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin', 'psychologist')
def get_by_psychologist(psychologist_id):
    """Get availability by psychologist ID"""
    return get_availability_by_psychologist(psychologist_id)

@availability_bp.route('/api/availability/<availability_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def update_status(availability_id):
    return update_availability_status(availability_id)

@availability_bp.route('/api/availability/<availability_id>', methods=['DELETE'])
@authenticate_jwt_user
@role_required('psychologist')
def delete(availability_id):
    return delete_availability(availability_id)

@availability_bp.route('/api/availability/populate-n-days', methods=['POST'])
@authenticate_jwt_user
@role_required('admin')
def populate_n_days():
    return create_availability_slots_for_all_psychologists()

@availability_bp.route('/api/availability/next-7-days', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin', 'psychologist')
def next_7_days():
    """Get availability for next 7 days"""
    return get_availability_for_psychologist()

@availability_bp.route('/api/availability/toggle-day', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def toggle_day():
    """Toggle availability for full day (psychologist only)"""
    return toggle_availability_full_day()

@availability_bp.route('/api/availability/toggle-segment', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def toggle_segment():
    return toggle_availability_segment()

@availability_bp.route('/api/availability/toggle-slot', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def toggle_slot():
    return toggle_availability_slot()

@availability_bp.route('/api/break', methods=['GET'])
@authenticate_jwt_user
@role_required('psychologist')
def get_breaks():
    """Get psychologist breaks (psychologist only)"""
    return get_psychologist_breaks()

@availability_bp.route('/api/break/add', methods=['POST'])
@authenticate_jwt_user
@role_required('psychologist')
def add_break():
    return add_psychologist_break()

@availability_bp.route('/api/break/delete', methods=['DELETE'])
@authenticate_jwt_user
@role_required('psychologist')
def delete_break():
    return delete_psychologist_break()

@availability_bp.route('/api/availability/cron/daily-maintenance', methods=['POST'])
@authenticate_jwt_user
@role_required('admin')
def daily_maintenance():
    """
    Daily cron job endpoint: Maintain 60-day rolling availability window
    
    Schedule: Every day at 3:00 AM
    Cron: 0 3 * * *
    
    This endpoint:
    - Maintains 60-day rolling window from current date for all psychologists
    - Extends existing psychologists' slots to maintain 60-day coverage
    - Creates full 60 days for new psychologists
    - Handles holidays and weekends automatically
    - Uses smart gap-filling logic to avoid duplicates
    
    Usage:
    curl -X POST "https://your-api.com/api/availability/cron/daily-maintenance" \
      -H "Authorization: Bearer $ADMIN_TOKEN"
    """
    return daily_maintain_60_day_rolling_window()