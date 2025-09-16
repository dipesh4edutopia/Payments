from flask import Blueprint, request, jsonify
from src.config import get_supabase_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response, NotFoundError
from src.authMiddleware import authenticate_jwt, role_required
import logging

logger = logging.getLogger(__name__)
admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/api/admin/transactions', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_transactions():
    """List all admin transactions with pagination"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Get total count
    count_result = supabase.table('admin_transactions').select('*', count='exact').execute()
    total = count_result.count
    
    # Get paginated results
    result = supabase.table('admin_transactions') \
        .select('*') \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} admin transactions (page {page})")
    
    return success_response(
        data={
            'transactions': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        },
        message="Admin transactions retrieved successfully"
    )

@admin_bp.route('/api/admin/transactions/<transaction_id>', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def get_transaction(transaction_id):
    """Get specific admin transaction by ID"""
    if not transaction_id:
        raise ValidationError("Transaction ID is required")
    
    supabase = get_supabase_client()
    result = supabase.table('admin_transactions').select('*').eq('id', transaction_id).execute()
    
    if not result.data:
        raise NotFoundError("Transaction", transaction_id)
    
    logger.info(f"Retrieved admin transaction: {transaction_id}")
    return success_response(
        data=result.data[0],
        message="Transaction retrieved successfully"
    )

@admin_bp.route('/api/admin/refunds', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_refunds():
    """List all user refunds with pagination"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Get total count
    count_result = supabase.table('user_refunds').select('*', count='exact').execute()
    total = count_result.count
    
    # Get paginated results
    result = supabase.table('user_refunds') \
        .select('*') \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} refunds (page {page})")
    
    return success_response(
        data={
            'refunds': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        },
        message="Refunds retrieved successfully"
    )

@admin_bp.route('/api/admin/refunds/<refund_id>', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def get_refund(refund_id):
    """Get specific refund by ID"""
    if not refund_id:
        raise ValidationError("Refund ID is required")
    
    supabase = get_supabase_client()
    result = supabase.table('user_refunds').select('*').eq('id', refund_id).execute()
    
    if not result.data:
        raise NotFoundError("Refund", refund_id)
    
    logger.info(f"Retrieved refund: {refund_id}")
    return success_response(
        data=result.data[0],
        message="Refund retrieved successfully"
    )

@admin_bp.route('/api/admin/users', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_users():
    """List all users with pagination"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Get total count
    count_result = supabase.table('users').select('*', count='exact').execute()
    total = count_result.count
    
    # Get paginated results (exclude sensitive fields)
    result = supabase.table('users') \
        .select('id, username, email, is_verified, created_at, role') \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} users (page {page})")
    
    return success_response(
        data={
            'users': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        },
        message="Users retrieved successfully"
    )

@admin_bp.route('/api/admin/psychologists', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_psychologists():
    """List all psychologists with pagination"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Get total count
    count_result = supabase.table('psychologists').select('*', count='exact').execute()
    total = count_result.count
    
    # Get paginated results
    result = supabase.table('psychologists') \
        .select('*') \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} psychologists (page {page})")
    
    return success_response(
        data={
            'psychologists': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        },
        message="Psychologists retrieved successfully"
    )

@admin_bp.route('/api/admin/bookings', methods=['GET'])
@authenticate_jwt
@role_required('admin')
@with_error_handling
def list_bookings():
    """List all bookings with pagination"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    status_filter = request.args.get('status')  # Optional status filter
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Build query with optional status filter
    query = supabase.table('bookings').select('*', count='exact')
    if status_filter:
        query = query.eq('booking_status', status_filter)
    
    # Get total count
    count_result = query.execute()
    total = count_result.count
    
    # Get paginated results
    query = supabase.table('bookings').select('*')
    if status_filter:
        query = query.eq('booking_status', status_filter)
    
    result = query \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} bookings (page {page}, status: {status_filter or 'all'})")
    
    return success_response(
        data={
            'bookings': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            },
            'filters': {
                'status': status_filter
            }
        },
        message="Bookings retrieved successfully"
    )