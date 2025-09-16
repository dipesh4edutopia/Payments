#!/usr/bin/env python3
"""
Test environment variable loading to debug .env file issues
"""

import os
from dotenv import load_dotenv

def test_env_loading():
    print("🔍 Testing .env file loading...")
    print("=" * 50)
    
    # Test different .env file paths
    possible_paths = [
        '.env',
        './.env',
        os.path.join(os.getcwd(), '.env'),
        os.path.join(os.path.dirname(__file__), '.env')
    ]
    
    for path in possible_paths:
        print(f"\n📁 Trying path: {path}")
        if os.path.exists(path):
            print(f"   ✅ File exists")
            try:
                load_dotenv(path, verbose=True, override=True)
                print(f"   ✅ Loaded successfully")
                break
            except Exception as e:
                print(f"   ❌ Error loading: {e}")
        else:
            print(f"   ❌ File not found")
    
    print(f"\n📋 Current environment variables:")
    print("-" * 50)
    
    # Test the specific variables that were missing
    test_vars = [
        'SUPABASE_URL',
        'SUPABASE_KEY', 
        'SUPABASE_SERVICE_KEY',
        'JWT_SECRET_KEY',
        'ADMIN_EMAIL',
        'ADMIN_PASSWORD',
        'RAZORPAY_KEY_ID',
        'SMTP_SERVER',
        'SMTP_USER'
    ]
    
    for var in test_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if any(sensitive in var.lower() for sensitive in ['password', 'secret', 'key']):
                display_value = f"{'*' * min(len(value), 8)}... (masked)"
            else:
                display_value = value
            print(f"✅ {var:<20} = {display_value}")
        else:
            print(f"❌ {var:<20} = NOT SET")

if __name__ == "__main__":
    test_env_loading()
