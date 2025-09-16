import requests
import os
import logging
from datetime import datetime, timedelta
from flask import request, jsonify
from src.database_config import get_supabase_client
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Get Supabase client
supabase = get_supabase_client()

BHASH_SMS_PASSWORD = os.getenv("BHASH_SMS_PASSWORD")

def send_bhash_sms(phone, text):
    """Send SMS using Bhash SMS service"""
    try:
        response = requests.get('http://bhashsms.com/api/sendmsg.php', params={
            'user': 'Syneptlabs_01',
            'pass': BHASH_SMS_PASSWORD,
            'sender': 'BUZWAP',
            'phone': phone,
            'text': text,
            'priority': 'wa',
            'stype': 'normal'
        })
        
        print(f'✅ Message sent successfully: {response.text}')
        return response.text
    except Exception as error:
        print(f'❌ Failed to send message: {error}')
        raise error

# Credit functions moved to userController.py to avoid duplication
# We'll import the function when needed to avoid circular imports

def update_user_credits_safe(user_id, credit_amount):
    """Safely update user credits using the userController function"""
    try:
        from src.userController import update_user_credits
        result = update_user_credits(user_id, credit_amount)
        return result
    except Exception as e:
        logger.error(f"Error updating user credits: {e}")
        return jsonify({"error": "Failed to update user credits"}), 500

def create_booking():
    """Create a new booking"""
    try:
        data = request.get_json()
        
        required_fields = ['user_id', 'psychologist_id', 'booking_date', 'start_time', 'payment']
        for field in required_fields:
            if not data.get(field):
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        booking_data = {
            "user_id": data['user_id'],
            "psychologist_id": data['psychologist_id'],
            "booking_date": data['booking_date'],
            "start_time": data['start_time'],
            "end_time": data.get('end_time'),
            "payment": data['payment'],
            "status": data.get('status', 'Booked'),
            "present": data.get('present', False),
            "rating": data.get('rating'),
            "comments_user": data.get('comments_user', ''),
            "comments_psychologist": data.get('comments_psychologist', ''),
            "cancelled_by_type": data.get('cancelled_by_type', 'NA'),
            "cancelled_by_person_name": data.get('cancelled_by_person_name', 'NA'),
            "cancelled_timestamp": data.get('cancelled_timestamp', '2000-01-01T10:30:00Z'),
            "rescheduled_by_type": data.get('rescheduled_by_type', 'NA'),
            "rescheduled_by_person_name": data.get('rescheduled_by_person_name', 'NA'),
            "rescheduled_timestamp": data.get('rescheduled_timestamp', '2000-01-01T10:30:00Z')
        }
        
        result = supabase.table('bookings').insert(booking_data).execute()
        
        if result.data:
            booking_data['id'] = result.data[0]['id']
            return jsonify({"message": "Booking created", "booking": booking_data}), 201
        else:
            return jsonify({"error": "Failed to create booking"}), 500
            
    except Exception as error:
        print(f"❌ Error creating booking: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def get_bookings_by_user(user_id):
    """Get bookings by user ID"""
    try:
        if not user_id:
            return jsonify({"error": "User ID is required"}), 400
        
        # Get all bookings for the user
        booking_result = supabase.table('bookings').select('*').eq('user_id', user_id).neq('status', 'Completed').order('start_time', desc=True).execute()
        
        if not booking_result.data:
            return jsonify({"bookings": []}), 200
        
        # Get unique psychologist IDs
        psychologist_ids = list(set([booking['psychologist_id'] for booking in booking_result.data]))
        
        # Fetch psychologist names
        name_map = {}
        for psychologist_id in psychologist_ids:
            psychologist_result = supabase.table('psychologists').select('name').eq('id', psychologist_id).execute()
            if psychologist_result.data:
                name_map[psychologist_id] = psychologist_result.data[0]['name']
            else:
                name_map[psychologist_id] = "Unknown"
        
        # Format results
        result = []
        for booking in booking_result.data:
            result.append({
                "bookingId": booking['id'],
                "psychologist_name": name_map.get(booking['psychologist_id'], "Unknown"),
                "date": booking['booking_date'],
                "time": datetime.fromisoformat(booking['start_time'].replace('Z', '+00:00')).strftime('%H:%M:%S'),
                "payment": booking['payment'],
                "status": booking['status']
            })
        
        return jsonify({"bookings": result}), 200
        
    except Exception as error:
        print(f'❌ Error fetching user bookings: {error}')
        return jsonify({"error": "Internal Server Error"}), 500

def check_refund_eligibility(booking_id):
    """Check if booking is eligible for refund"""
    try:
        if not booking_id:
            return jsonify({"error": "Booking_Id is required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        booking = booking_result.data[0]
        session_time = datetime.fromisoformat(booking['start_time'].replace('Z', '+00:00'))
        now = datetime.now(session_time.tzinfo)
        hours_diff = (session_time - now).total_seconds() / 3600  # in hours
        is_refundable = hours_diff >= 48
        
        return jsonify({
            "message": f"Booking is {'eligible' if is_refundable else 'not eligible'} for refund.",
            "booking_id": booking_id,
            "booking_start_time": booking['start_time'],
            "current_time": now.isoformat(),
            "hours_until_session": round(hours_diff, 2),
            "refundable": is_refundable
        }), 200
        
    except Exception as error:
        print(f"❌ Error checking refund eligibility: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def _calculate_reschedule_fee(booking):
    """Helper function to calculate reschedule fee safely."""
    old_slot = datetime.fromisoformat(booking['start_time'].replace('Z', '+00:00'))
    now = datetime.now(old_slot.tzinfo)
    hours_until_session = (old_slot - now).total_seconds() / 3600

    payment_info = booking.get('payment', {})
    payment_amount = payment_info.get('amount', 0) if isinstance(payment_info, dict) else (booking.get('payment', 0) or 0)

    try:
        payment_amount = float(payment_amount)
    except (ValueError, TypeError):
        payment_amount = 0.0

    reschedule_fee = 0.2 * payment_amount if hours_until_session < 48 else 0
    return reschedule_fee, hours_until_session

def check_reschedule_cost(booking_id):
    """Check cost for rescheduling a booking"""
    try:
        if not booking_id:
            return jsonify({"error": "Booking ID is required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        booking = booking_result.data[0]
        reschedule_fee, hours_until_session = _calculate_reschedule_fee(booking)
        
        is_free = reschedule_fee == 0
        
        return jsonify({
            "message": "Rescheduling is free (more than 48 hours in advance)" if is_free else f"Rescheduling will cost ₹{reschedule_fee} (less than 48 hours in advance)",
            "reschedule_fee": reschedule_fee,
            "refundable": is_free
        }), 200
        
    except Exception as error:
        print(f"❌ Error checking reschedule cost: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def cancel_booking_by_user(booking_id):
    """Cancel booking by user"""
    try:
        if not booking_id:
            return jsonify({"error": "Booking_Id is required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        booking = booking_result.data[0]
        current_status = booking['status']
        
        if current_status == "Cancelled":
            return jsonify({"error": "Booking is already cancelled"}), 400
        
        session_time = datetime.fromisoformat(booking['start_time'].replace('Z', '+00:00'))
        now = datetime.now(session_time.tzinfo)
        hours_diff = (session_time - now).total_seconds() / 3600  # convert to hours
        is_refundable = hours_diff >= 48
        
        # Update booking status
        update_data = {
            "status": "Cancelled",
            "cancellation_time": now.isoformat(),
            "refundable": is_refundable
        }
        
        supabase.table('bookings').update(update_data).eq('id', booking_id).execute()
        
        if not is_refundable:
            # Add admin transaction
            transaction_data = {
                "booking_id": booking_id,
                "booking_amount": booking['payment']['amount'],
                "earned_amount": booking['payment']['amount'] * 1,
                "function_text": 'CancelledBooking',
                "created_at": now.isoformat()
            }
            supabase.table('admin_transactions').insert(transaction_data).execute()
        
        if is_refundable:
            # Get user details for refund
            user_result = supabase.table('users').select('*').eq('id', booking['user_id']).execute()
            
            if not user_result.data:
                raise Exception(f"User not found for ID: {booking['user_id']}")
            
            user_data = user_result.data[0]
            refund_data = {
                "user_id": booking['user_id'],
                "user_name": user_data['name'],
                "user_phone": user_data['phone_number'],
                "refund_amount": booking['payment']['amount'],
                "booking_id": booking['id'],
                "refund_type": 'Cancellation Successful by User',
                "created_at": now.isoformat()
            }
            supabase.table('user_refunds').insert(refund_data).execute()
            print(f"✅ Refund record added for UserID: {user_data['name']}, BookingId: {booking['id']}")
        
        return jsonify({
            "message": f"Booking cancelled successfully. Refund {'eligible will be done in 14 working days' if is_refundable else 'not eligible'}.",
            "refundable": is_refundable
        }), 200
        
    except Exception as error:
        print(f'❌ Error cancelling booking: {error}')
        return jsonify({"error": "Internal Server Error"}), 500

def reschedule_booking_by_user(booking_id):
    """Reschedule booking by user"""
    try:
        data = request.get_json()
        new_start_time = data.get('new_start_time')
        
        if not booking_id or not new_start_time:
            return jsonify({"error": "Booking ID and new_start_time are required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        booking = booking_result.data[0]
        reschedule_fee, hours_until_session = _calculate_reschedule_fee(booking)
        now = datetime.now(datetime.fromisoformat(booking['start_time'].replace('Z', '+00:00')).tzinfo)
        new_slot = datetime.fromisoformat(new_start_time.replace('Z', '+00:00'))
        
        is_free = reschedule_fee == 0
        
        # Get psychologist details
        psychologist_result = supabase.table('psychologists').select('*').eq('id', booking['psychologist_id']).execute()
        
        if not psychologist_result.data:
            return jsonify({"error": "Psychologist not found"}), 404
        
        psychologist = psychologist_result.data[0]
        
        # Calculate earnings
        earnings = reschedule_fee * 0.5
        admin_share = reschedule_fee * 0.5
        
        # Update booking
        booking_update = {
            "start_time": new_start_time,
            "status": "Rescheduled"
        }
        supabase.table('bookings').update(booking_update).eq('id', booking_id).execute()
        
        if not is_free:
            # Update psychologist earnings
            updated_earnings = {
                "total_earnings": (psychologist.get('total_earnings', 0) + earnings),
                "due_payment": (psychologist.get('due_payment', 0) + earnings),
                "monthly_earnings": (psychologist.get('monthly_earnings', 0) + earnings)
            }
            supabase.table('psychologists').update(updated_earnings).eq('id', booking['psychologist_id']).execute()
            
            # Add admin transaction
            transaction_data = {
                "booking_id": booking_id,
                "booking_amount": booking['payment'],
                "earned_amount": admin_share,
                "function_text": 'RescheduledBooking',
                "created_at": now.isoformat()
            }
            supabase.table('admin_transactions').insert(transaction_data).execute()
        
        return jsonify({
            "message": f"Booking rescheduled {'for free' if is_free else f'with ₹{reschedule_fee} fee'}",
            "reschedule_fee": reschedule_fee,
            "psychologist_credited": earnings,
            "synept_admin_credited": admin_share
        }), 200
        
    except Exception as error:
        print(f'❌ Error rescheduling booking: {error}')
        return jsonify({"error": "Internal Server Error"}), 500

def process_completed_bookings():
    """Process completed bookings"""
    try:
        now = datetime.now()
        one_hour_ago = now - timedelta(hours=1)
        
        # Get bookings that should be completed
        booking_result = supabase.table('bookings').select('*').lte('booking_timeslot', one_hour_ago.isoformat()).in_('status', ['Booked', 'Rescheduled']).execute()
        
        if not booking_result.data:
            print("✅ No bookings to process at this time.")
            return jsonify({"message": "✅ No bookings to process at this time."}), 201
        
        for booking in booking_result.data:
            booking_id = booking['id']
            is_present = booking['present']
            
            update_data = {
                "status": "Completed",
                "completion_time": now.isoformat()
            }
            
            supabase.table('bookings').update(update_data).eq('id', booking_id).execute()
            
            # Add admin transaction
            transaction_data = {
                "booking_id": booking_id,
                "booking_amount": booking['payment'],
                "earned_amount": booking['payment'] * 0.2,
                "function_text": 'ProcessComplete',
                "created_at": now.isoformat()
            }
            supabase.table('admin_transactions').insert(transaction_data).execute()
            
            # Update psychologist earnings
            psychologist_result = supabase.table('psychologists').select('*').eq('id', booking['psychologist_id']).execute()
            
            if psychologist_result.data:
                psychologist = psychologist_result.data[0]
                earnings = booking['payment'] * 0.80
                updated_earnings = {
                    "total_earnings": (psychologist.get('total_earnings', 0) + earnings),
                    "due_payment": (psychologist.get('due_payment', 0) + earnings),
                    "monthly_earnings": (psychologist.get('monthly_earnings', 0) + earnings)
                }
                supabase.table('psychologists').update(updated_earnings).eq('id', booking['psychologist_id']).execute()
            
            # Send SMS notifications
            if is_present:
                send_bhash_sms("9422421316", "syne_uti")
            else:
                send_bhash_sms("9422421316", "syne_uti")
        
        print(f"✅ Processed {len(booking_result.data)} bookings successfully.")
        return jsonify({"message": f"✅ Processed {len(booking_result.data)} bookings successfully."}), 200
        
    except Exception as error:
        print(f"❌ Error processing completed bookings: {error}")
        return jsonify({"message": str(error)}), 404

def add_psychologist_comments(booking_id):
    """Add psychologist comments to booking"""
    try:
        data = request.get_json()
        comments_psychologist = data.get('comments_psychologist')
        
        if not comments_psychologist or comments_psychologist.strip() == "":
            return jsonify({"error": "Comments_Psychologist is required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        result = supabase.table('bookings').update({"comments_psychologist": comments_psychologist}).eq('id', booking_id).execute()
        
        if result.data:
            return jsonify({"message": "Psychologist comment added successfully."}), 200
        else:
            return jsonify({"error": "Failed to add comment"}), 500
        
    except Exception as error:
        print(f"❌ Error saving psychologist comment: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def mark_session_attendance(booking_id):
    """Mark session attendance"""
    try:
        data = request.get_json()
        present = data.get('present')
        
        if not isinstance(present, bool):
            return jsonify({"error": "'present' must be true or false"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        result = supabase.table('bookings').update({"present": present}).eq('id', booking_id).execute()
        
        if result.data:
            return jsonify({
                "message": f"User marked as {'present' if present else 'absent'} successfully.",
                "present": present
            }), 200
        else:
            return jsonify({"error": "Failed to mark attendance"}), 500
        
    except Exception as error:
        print(f"❌ Error marking attendance: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def add_user_comments(booking_id):
    """Add user comments to booking"""
    try:
        data = request.get_json()
        comments_user = data.get('comments_user')
        
        if not comments_user or comments_user.strip() == "":
            return jsonify({"error": "Comments_User is required"}), 400
        
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({"error": "Booking not found"}), 404
        
        result = supabase.table('bookings').update({"comments_user": comments_user}).eq('id', booking_id).execute()
        
        if result.data:
            return jsonify({"message": "User comment added successfully."}), 200
        else:
            return jsonify({"error": "Failed to add comment"}), 500
        
    except Exception as error:
        print(f"❌ Error saving user comment: {error}")
        return jsonify({"error": "Internal Server Error"}), 500

def cancel_by_psychologist(booking_id):
    """Cancel booking by psychologist"""
    try:
        # Get request data
        data = request.get_json() or {}
        cancellation_reason = data.get('cancellation_reason', 'Cancelled by psychologist')
        
        print(f"Attempting to cancel booking: {booking_id}")
        
        # Get booking details
        booking_result = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if not booking_result.data:
            return jsonify({
                "success": False,
                "error": "Booking not found",
                "code": "booking_not_found"
            }), 404
        
        booking = booking_result.data[0]
        print(f"Found booking: {booking}")
        
        # Get current time (timezone-aware)
        from datetime import timezone
        now = datetime.now(timezone.utc)
        
        # Try to parse session time - handle different formats
        try:
            session_time_str = booking.get('start_time')
            if session_time_str:
                # Parse the timezone-aware datetime
                session_time = datetime.fromisoformat(session_time_str.replace('Z', '+00:00'))
                hours_left = (session_time - now).total_seconds() / 3600
            else:
                hours_left = 0  # Default to immediate cancellation
        except Exception as date_error:
            print(f"Date parsing error: {date_error}")
            hours_left = 0  # Default to immediate cancellation
        
        print(f"Hours left until session: {hours_left}")
        
        # Update booking status using existing columns only
        update_data = {
            "status": "Cancelled",  # Match existing status format
            "cancelled_by_type": "psychologist",
            "cancelled_by_person_name": "Psychologist",
            "cancelled_timestamp": now.isoformat(),
            "cancellation_time": now.isoformat(),
            "updated_at": now.isoformat()
        }
        
        # Update the booking
        update_result = supabase.table('bookings').update(update_data).eq('id', booking_id).execute()
        
        if not update_result.data:
            return jsonify({
                "success": False,
                "error": "Failed to update booking status",
                "code": "update_failed"
            }), 500
        
        # Determine refund policy based on time left
        refund_message = ""
        if hours_left >= 24:
            refund_message = "Full refund will be processed within 24 hours."
        elif hours_left >= 2:
            refund_message = "Partial refund (50%) will be processed."
        else:
            refund_message = "No refund due to short notice cancellation."
        
        return jsonify({
            "success": True,
            "message": "Booking cancelled successfully by psychologist",
            "data": {
                "booking_id": booking_id,
                "cancelled_at": now.isoformat(),
                "cancelled_by": "psychologist",
                "cancelled_by_type": "psychologist",
                "refund_policy": refund_message,
                "hours_notice": round(hours_left, 2),
                "original_start_time": booking.get('start_time'),
                "booking_date": booking.get('booking_date')
            }
        }), 200
        
    except Exception as error:
        print(f"❌ Error in psychologist cancellation: {error}")
        print(f"❌ Error type: {type(error)}")
        print(f"❌ Error details: {str(error)}")
        logger.error(f"Psychologist cancellation error: {error}", exc_info=True)
        
        # Return more detailed error for debugging
        return jsonify({
            "success": False,
            "error": f"An error occurred while cancelling the booking: {str(error)}",
            "error_type": str(type(error).__name__),
            "code": "cancellation_error"
        }), 500

def handle_razorpay_webhook():
    """Handle Razorpay webhook"""
    try:
        event = request.get_json()
        
        # Only process payment.captured event
        if event.get('event') == 'payment.captured':
            payment_data = event['payload']['payment']['entity']
            
            payment_record = {
                "id": payment_data['id'],
                "amount": payment_data['amount'],
                "currency": payment_data['currency'],
                "email": payment_data.get('email'),
                "contact": payment_data.get('contact'),
                "method": payment_data.get('method'),
                "status": payment_data['status'],
                "order_id": payment_data.get('order_id'),
                "razorpay_created_at": payment_data['created_at'],
                "notes": payment_data.get('notes', {})
            }
            
            result = supabase.table('razorpay_payments').insert(payment_record).execute()
            
            if result.data:
                print(f"✅ Saved payment {payment_data['id']} to Supabase")
                return jsonify({"success": True}), 200
            else:
                print(f"🔥 Error saving payment: {result}")
                return jsonify({"error": "Error saving payment to Supabase"}), 500
        else:
            return jsonify({"message": "Event ignored"}), 200
            
    except Exception as error:
        print(f'🔥 Error saving payment: {error}')
        return jsonify({"error": "Error saving payment to Supabase"}), 500

