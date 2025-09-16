"""
Booking service for handling booking-related business logic.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from src.config import get_supabase_client

logger = logging.getLogger(__name__)

class BookingService:
    """Service class for booking operations"""
    
    def __init__(self):
        self.supabase = get_supabase_client()
    
    def create_booking(self, booking_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new booking"""
        try:
            result = self.supabase.table('bookings').insert(booking_data).execute()
            if result.data:
                logger.info(f"Booking created: {result.data[0]['id']}")
                return result.data[0]
            else:
                raise Exception("Failed to create booking")
        except Exception as e:
            logger.error(f"Error creating booking: {str(e)}")
            raise
    
    def get_booking_by_id(self, booking_id: str) -> Optional[Dict[str, Any]]:
        """Get booking by ID"""
        try:
            result = self.supabase.table('bookings').select('*').eq('id', booking_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error fetching booking {booking_id}: {str(e)}")
            raise
    
    def get_bookings_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all bookings for a user"""
        try:
            result = self.supabase.table('bookings').select('*').eq('user_id', user_id).execute()
            return result.data
        except Exception as e:
            logger.error(f"Error fetching bookings for user {user_id}: {str(e)}")
            raise
    
    def update_booking(self, booking_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update booking"""
        try:
            result = self.supabase.table('bookings').update(update_data).eq('id', booking_id).execute()
            if result.data:
                logger.info(f"Booking updated: {booking_id}")
                return result.data[0]
            else:
                raise Exception("Failed to update booking")
        except Exception as e:
            logger.error(f"Error updating booking {booking_id}: {str(e)}")
            raise
    
    def cancel_booking(self, booking_id: str) -> Dict[str, Any]:
        """Cancel a booking"""
        try:
            update_data = {
                'status': 'cancelled',
                'cancelled_at': datetime.now().isoformat()
            }
            return self.update_booking(booking_id, update_data)
        except Exception as e:
            logger.error(f"Error cancelling booking {booking_id}: {str(e)}")
            raise
