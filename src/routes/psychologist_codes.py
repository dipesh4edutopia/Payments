from flask import Blueprint, request, jsonify, g
from src.config import get_supabase_client, get_supabase_service_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response, NotFoundError
from src.authMiddleware import role_required, authenticate_jwt, generate_jwt_token
from src.utils.psychologist_code_utils import PsychologistCodeGenerator
import logging
import datetime

logger = logging.getLogger(__name__)
psychologist_codes_bp = Blueprint('psychologist_codes', __name__)


@psychologist_codes_bp.route('/generate', methods=['POST'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def generate_codes():
    """Generate new psychologist registration codes"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    try:
        count = int(data.get('count', 100))
    except (ValueError, TypeError):
        raise ValidationError("Count must be a valid integer")
    
    count = min(count, 1000)  # Max 1000 at a time
    
    if count < 1 or count > 1000:
        raise ValidationError("Count must be between 1 and 1000")
    
    supabase = get_supabase_service_client()  # Use service client for admin operations
    
    # Generate codes
    codes_data = PsychologistCodeGenerator.generate_batch_codes(count)
    
    # Prepare batch insert
    expires_at = (datetime.datetime.utcnow() + datetime.timedelta(days=30)).isoformat()
    
    # Skip created_by field to avoid foreign key constraint issues with admin user
    batch = [{
        'code': code_data['code'],
        'expires_at': expires_at,
        'is_active': True
    } for code_data in codes_data]
    
    # Insert in batches of 100
    for i in range(0, len(batch), 100):
        result = supabase.table('psychologist_codes').insert(batch[i:i+100]).execute()
        if not result.data:
            raise ValidationError(f"Failed to insert batch {i//100 + 1}")
    
    # Return sample of generated codes
    sample_codes = [code['code'] for code in codes_data[:5]]  # Return first 5 as sample
    
    logger.info(f"Generated {count} psychologist codes by admin {g.get('user', {}).get('id')}")
    
    return success_response(
        data={
            'count': count,
            'sample_codes': sample_codes
        },
        message=f"Successfully generated {count} codes",
        status_code=201
    )

@psychologist_codes_bp.route('/available', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_available_codes():
    """List all available (unused) psychologist codes"""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    except (ValueError, TypeError):
        raise ValidationError("Page and per_page must be valid integers")
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_service_client()  # Use service client for admin operations
    
    result = supabase.table('psychologist_codes') \
        .select('*', count='exact') \
        .eq('is_used', False) \
        .gt('expires_at', datetime.datetime.utcnow().isoformat()) \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} available codes (page {page})")
    
    return success_response(
        data={
            'codes': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': result.count,
                'total_pages': (result.count + per_page - 1) // per_page
            }
        },
        message="Available codes retrieved successfully"
    )

@psychologist_codes_bp.route('/used', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_used_codes():
    """List all used psychologist codes"""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    except (ValueError, TypeError):
        raise ValidationError("Page and per_page must be valid integers")
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_service_client()  # Use service client for admin operations
    
    result = supabase.table('psychologist_codes') \
        .select('*', count='exact') \
        .eq('is_used', True) \
        .order('used_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} used codes (page {page})")
    
    return success_response(
        data={
            'codes': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': result.count,
                'total_pages': (result.count + per_page - 1) // per_page
            }
        },
        message="Used codes retrieved successfully"
    )

@psychologist_codes_bp.route('/export', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def export_codes():
    """Export all unused codes as a text list"""
    supabase = get_supabase_service_client()  # Use service client for admin operations
    
    result = supabase.table('psychologist_codes') \
        .select('code') \
        .eq('is_used', False) \
        .gt('expires_at', datetime.datetime.utcnow().isoformat()) \
        .order('created_at', desc=True) \
        .execute()
    
    codes = [item['code'] for item in result.data]
    
    logger.info(f"Exported {len(codes)} unused codes")
    
    return success_response(
        data={
            'count': len(codes),
            'codes': codes
        },
        message="Codes exported successfully"
    )

@psychologist_codes_bp.route('/validate', methods=['POST'])
@authenticate_jwt
@with_error_handling
def validate_code():
    """Validate if a psychologist code is valid and available"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    code = data.get('code', '').strip()
    
    if not code:
        raise ValidationError("Code is required")
    
    supabase = get_supabase_client()
    
    # Check if code exists and is valid
    try:
        result = supabase.table('psychologist_codes') \
            .select('*') \
            .eq('code', code) \
            .single() \
            .execute()
    except Exception:
        # Code not found
        logger.info(f"Code validation failed - code not found: {code}")
        return success_response(
            data={
                'is_valid': False,
                'message': 'Invalid code'
            },
            message="Code validation completed"
        )
    
    if not result.data:
        return success_response(
            data={
                'is_valid': False,
                'message': 'Invalid code'
            },
            message="Code validation completed"
        )
        
    code_data = result.data
    current_time = datetime.datetime.utcnow().isoformat()
    
    is_valid = (not code_data['is_used'] and 
               code_data['is_active'] and 
               code_data['expires_at'] > current_time)
    
    if is_valid:
        message = 'Code is valid'
    elif code_data['is_used']:
        message = 'Code already used'
    elif code_data['expires_at'] <= current_time:
        message = 'Code has expired'
    else:
        message = 'Code is inactive'
    
    logger.info(f"Code validation: {code} - {message}")
    
    return success_response(
        data={
            'is_valid': is_valid,
            'message': message,
            'code_info': {
                'code': code_data['code'],
                'expires_at': code_data['expires_at'],
                'is_used': code_data['is_used'],
                'is_active': code_data['is_active']
            }
        },
        message="Code validation completed"
    )
