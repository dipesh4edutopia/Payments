from flask import Blueprint, request, jsonify, current_app
from src.config import get_supabase_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response, NotFoundError, ServerError, DatabaseError
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required
import razorpay
import logging
import hmac
import hashlib
from datetime import datetime

logger = logging.getLogger(__name__)
payments_bp = Blueprint('payments', __name__)

# Initialize Razorpay client with settings from config
razorpay_client = None
if settings.razorpay_key_id and settings.razorpay_key_secret:
    razorpay_client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))
else:
    logger.warning("Razorpay credentials not configured")

@payments_bp.route('/api/payments/create-order', methods=['POST'])
@authenticate_jwt_user
@with_error_handling
def create_order():
    """Create Razorpay payment order"""
    if not razorpay_client:
        raise ValidationError("Payment gateway not configured")
    
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    amount = data.get('amount')
    currency = data.get('currency', 'INR')
    receipt = data.get('receipt', f'receipt#{hash(str(data))}')
    
    if not amount:
        raise ValidationError("Amount is required")
    
    try:
        amount_int = int(float(amount))
        if amount_int <= 0:
            raise ValidationError("Amount must be greater than 0")
    except (ValueError, TypeError):
        raise ValidationError("Invalid amount format")
    
    try:
        order = razorpay_client.order.create({
            'amount': amount_int * 100,  # Razorpay expects paise
            'currency': currency,
            'receipt': receipt,
            'payment_capture': 1
        })
        
        logger.info(f"Razorpay order created: {order['id']} for amount: {amount}")
        
        return success_response(
            data={
                'order_id': order['id'],
                'amount': order['amount'],
                'currency': order['currency'],
                'key_id': settings.razorpay_key_id
            },
            message="Payment order created successfully",
            status_code=201
        )
    except razorpay.errors.RazorpayError as e:
        logger.error(f"Razorpay error creating order: {e}")
        raise ValidationError(f"Payment gateway error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error creating payment order: {e}")
        raise ValidationError("Failed to create payment order")

@payments_bp.route('/api/payments/status/<payment_id>', methods=['GET'])
@authenticate_jwt_user
@with_error_handling
def payment_status(payment_id):
    """Get payment status by payment ID"""
    if not payment_id:
        raise ValidationError("Payment ID is required")
    
    supabase = get_supabase_client()
    result = supabase.table('razorpay_payments').select('*').eq('id', payment_id).execute()
    
    if not result.data:
        raise NotFoundError("Payment", payment_id)
    
    logger.info(f"Payment status retrieved for: {payment_id}")
    return success_response(
        data=result.data[0],
        message="Payment status retrieved successfully"
    )

@payments_bp.route('/api/payments/webhook', methods=['POST'])
def razorpay_webhook():
    """Handle Razorpay webhook events"""
    try:
        # Get webhook signature from headers
        webhook_signature = request.headers.get('X-Razorpay-Signature')
        if not webhook_signature:
            logger.warning("Webhook received without signature")
            return jsonify({"status": "error", "message": "Missing signature"}), 400

        # Get webhook secret from config
        webhook_secret = current_app.config.get('RAZORPAY_WEBHOOK_SECRET')
        if not webhook_secret:
            logger.error("Webhook secret not configured")
            return jsonify({"status": "error", "message": "Server error"}), 500

        # Verify webhook signature
        try:
            body = request.get_data(as_text=True)
            expected_signature = hmac.new(
                webhook_secret.encode('utf-8'),
                body.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()

            if not hmac.compare_digest(webhook_signature, expected_signature):
                logger.warning("Invalid webhook signature")
                return jsonify({"status": "error", "message": "Invalid signature"}), 400

        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}")
            return jsonify({"status": "error", "message": "Invalid request"}), 400

        # Process the webhook payload
        payload = request.get_json()
        event = payload.get('event')
        
        logger.info(f"Processing webhook event: {event}")

        if event == 'payment.captured':
            return handle_payment_captured(payload)
        elif event == 'refund.processed':
            return handle_refund_processed(payload)
        else:
            logger.info(f"Unhandled webhook event: {event}")
            return jsonify({"status": "success"})

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": "Internal server error"}), 500

def handle_payment_captured(payload):
    """Handle payment.captured event"""
    try:
        payment = payload['payload']['payment']['entity']
        payment_id = payment['id']
        
        # Update payment status in database
        supabase = get_supabase_client()
        update_data = {
            'status': payment.get('status'),
            'method': payment.get('method'),
            'bank': payment.get('bank'),
            'card_id': payment.get('card_id'),
            'email': payment.get('email'),
            'contact': payment.get('contact'),
            'fee': payment.get('fee'),
            'tax': payment.get('tax'),
            'updated_at': 'now()',
            'payload': payment
        }
        
        # Update payment record
        supabase.table('razorpay_payments')\
               .update(update_data)\
               .eq('id', payment_id)\
               .execute()
        
        logger.info(f"Updated payment status for {payment_id} to {payment.get('status')}")
        return jsonify({"status": "success"})

    except Exception as e:
        logger.error(f"Error handling payment.captured: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500

def handle_refund_processed(payload):
    """Handle refund.processed event"""
    try:
        refund = payload['payload']['refund']['entity']
        payment_id = refund['payment_id']
        
        # Update refund status in database
        supabase = get_supabase_client()
        
        # Insert or update refund record
        refund_data = {
            'refund_id': refund['id'],
            'payment_id': payment_id,
            'amount': refund['amount'],
            'currency': refund.get('currency', 'INR'),
            'status': refund['status'],
            'speed_processed': refund.get('speed_processed'),
            'notes': refund.get('notes', {}),
            'created_at': datetime.fromtimestamp(refund['created_at']).isoformat(),
            'updated_at': 'now()'
        }
        
        # Check if refund already exists
        existing = supabase.table('razorpay_refunds')\
                         .select('*')\
                         .eq('refund_id', refund['id'])\
                         .execute()
        
        if existing.data:
            # Update existing refund
            supabase.table('razorpay_refunds')\
                   .update(refund_data)\
                   .eq('refund_id', refund['id'])\
                   .execute()
        else:
            # Insert new refund
            supabase.table('razorpay_refunds').insert(refund_data).execute()
        
        # Update payment's refund status
        supabase.table('razorpay_payments')\
               .update({'refund_status': refund['status'], 'updated_at': 'now()'})\
               .eq('id', payment_id)\
               .execute()
        
        logger.info(f"Processed refund {refund['id']} for payment {payment_id}")
        return jsonify({"status": "success"})

    except Exception as e:
        logger.error(f"Error handling refund.processed: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500

@payments_bp.route('/api/payments', methods=['GET'])
@authenticate_jwt_user
@role_required('admin')
@with_error_handling
def list_payments():
    """List all payments (admin only)"""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', settings.page_size)), 100)
    
    if page < 1 or per_page < 1:
        raise ValidationError("Page and per_page must be positive integers")
    
    supabase = get_supabase_client()
    
    # Get total count
    count_result = supabase.table('razorpay_payments').select('*', count='exact').execute()
    total = count_result.count
    
    # Get paginated results
    result = supabase.table('razorpay_payments') \
        .select('*') \
        .order('created_at', desc=True) \
        .range((page-1)*per_page, page*per_page-1) \
        .execute()
    
    logger.info(f"Retrieved {len(result.data)} payments (page {page})")
    
    return success_response(
        data={
            'payments': result.data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_pages': (total + per_page - 1) // per_page
            }
        },
        message="Payments retrieved successfully"
    )