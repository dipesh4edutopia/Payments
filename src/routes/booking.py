from flask import Blueprint, request
from src.BookingController import (
    create_booking, get_bookings_by_user, check_refund_eligibility, check_reschedule_cost,
    cancel_booking_by_user, reschedule_booking_by_user, process_completed_bookings,
    add_psychologist_comments, mark_session_attendance, add_user_comments,
    cancel_by_psychologist, handle_razorpay_webhook
)
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required
from src.middleware.premium_middleware import require_premium, premium_info, check_booking_limits

booking_bp = Blueprint('booking', __name__)

@booking_bp.route('/api/bookings', methods=['POST'])
@authenticate_jwt_user
@role_required('user', 'admin')
@check_booking_limits(booking_count_limit=5)  # Non-premium users limited to 5 bookings
@premium_info()
def create():
    return create_booking()

@booking_bp.route('/api/bookings/user/<user_id>', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin')
def get_by_user(user_id):
    return get_bookings_by_user(user_id)

@booking_bp.route('/api/bookings/check-refund-eligibility/<booking_id>', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin')
def check_refund(booking_id):
    return check_refund_eligibility(booking_id)

@booking_bp.route('/api/bookings/check-reschedule-cost/<booking_id>', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin')
def check_reschedule(booking_id):
    return check_reschedule_cost(booking_id)

@booking_bp.route('/api/bookings/cancel-user/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('user', 'admin')
def cancel_user(booking_id):
    return cancel_booking_by_user(booking_id)

@booking_bp.route('/api/bookings/cancel-psy/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def cancel_psy(booking_id):
    return cancel_by_psychologist(booking_id)

@booking_bp.route('/api/bookings/reschedule-user/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('user', 'admin')
@premium_info()  # Add premium context for potential free rescheduling
def reschedule_user(booking_id):
    return reschedule_booking_by_user(booking_id)

@booking_bp.route('/api/bookings/process-completed-bookings', methods=['GET'])
@authenticate_jwt_user
@role_required('admin')
def process_completed():
    return process_completed_bookings()

@booking_bp.route('/api/bookings/add-psy-comment/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
@require_premium(feature='session_recordings')  # Premium feature for detailed comments
def add_psy_comment(booking_id):
    return add_psychologist_comments(booking_id)

@booking_bp.route('/api/bookings/add-user-comment/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('user', 'admin')
def add_user_comment(booking_id):
    return add_user_comments(booking_id)

@booking_bp.route('/api/bookings/mark-present/<booking_id>', methods=['PATCH'])
@authenticate_jwt_user
@role_required('psychologist')
def mark_present(booking_id):
    return mark_session_attendance(booking_id)

@booking_bp.route('/api/webhook', methods=['POST'])
def webhook():
    return handle_razorpay_webhook()