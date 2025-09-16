from flask import Blueprint, request, jsonify
from src.config import get_supabase_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response, NotFoundError
from src.authMiddleware import authenticate_jwt, role_required
import logging

logger = logging.getLogger(__name__)
holidays_bp = Blueprint('holidays', __name__)

@holidays_bp.route('/api/holidays', methods=['GET'])
@with_error_handling
def list_holidays():
    """List all holidays"""
    supabase = get_supabase_client()
    result = supabase.table('holidays').select('*').order('date').execute()
    
    logger.info(f"Retrieved {len(result.data)} holidays")
    return success_response(
        data={'holidays': result.data},
        message="Holidays retrieved successfully"
    )

@holidays_bp.route('/api/holidays', methods=['POST'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def add_holiday():
    """Add a new holiday (admin only)"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    date = data.get('date', '').strip()
    description = data.get('description', '').strip()
    
    if not date or not description:
        raise ValidationError("Date and description are required")
    
    supabase = get_supabase_client()
    result = supabase.table('holidays').insert({
        'date': date,
        'description': description
    }).execute()
    
    if not result.data:
        raise ValidationError("Failed to add holiday")
    
    logger.info(f"Holiday added: {date} - {description}")
    return success_response(
        data=result.data[0],
        message="Holiday added successfully",
        status_code=201
    )

@holidays_bp.route('/api/holidays/<holiday_id>', methods=['DELETE'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def delete_holiday(holiday_id):
    """Delete a holiday (admin only)"""
    if not holiday_id:
        raise ValidationError("Holiday ID is required")
    
    supabase = get_supabase_client()
    
    # Check if holiday exists
    check_result = supabase.table('holidays').select('*').eq('id', holiday_id).execute()
    if not check_result.data:
        raise NotFoundError("Holiday", holiday_id)
    
    result = supabase.table('holidays').delete().eq('id', holiday_id).execute()
    
    logger.info(f"Holiday deleted: {holiday_id}")
    return success_response(
        message="Holiday deleted successfully"
    )