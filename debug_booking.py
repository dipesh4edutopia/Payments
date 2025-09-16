#!/usr/bin/env python3
"""
Debug script to check booking table and data
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

from src.database_config import get_supabase_client

def debug_booking():
    """Debug booking table and specific booking ID"""
    
    booking_id = "f7dd763-922d-47be-abe4-6ae06be6c168"
    
    try:
        supabase = get_supabase_client()
        print(f"✅ Supabase client initialized successfully")
        
        # Check if bookings table exists and get structure
        print(f"\n🔍 Checking bookings table...")
        
        # Try to get all bookings (limit 5 for testing)
        all_bookings = supabase.table('bookings').select('*').limit(5).execute()
        print(f"📊 Found {len(all_bookings.data)} bookings in table")
        
        if all_bookings.data:
            print(f"📋 Sample booking structure:")
            sample_booking = all_bookings.data[0]
            for key, value in sample_booking.items():
                print(f"   {key}: {type(value).__name__} = {value}")
        
        # Try to find the specific booking
        print(f"\n🎯 Looking for booking ID: {booking_id}")
        specific_booking = supabase.table('bookings').select('*').eq('id', booking_id).execute()
        
        if specific_booking.data:
            print(f"✅ Found booking: {specific_booking.data[0]}")
        else:
            print(f"❌ Booking not found with ID: {booking_id}")
            
            # Try to find any bookings with similar ID pattern
            print(f"\n🔍 Searching for bookings with UUID-like IDs...")
            uuid_bookings = supabase.table('bookings').select('id').execute()
            
            uuid_like_ids = []
            for booking in uuid_bookings.data:
                booking_id_str = str(booking['id'])
                if len(booking_id_str) > 30 and '-' in booking_id_str:
                    uuid_like_ids.append(booking_id_str)
            
            if uuid_like_ids:
                print(f"📋 Found {len(uuid_like_ids)} UUID-like booking IDs:")
                for uid in uuid_like_ids[:5]:  # Show first 5
                    print(f"   {uid}")
            else:
                print(f"📋 No UUID-like booking IDs found")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"❌ Error type: {type(e)}")

if __name__ == "__main__":
    print("🔧 Debugging booking table and data...")
    debug_booking()
