#!/usr/bin/env python3
"""
Environment Variables Validation Script
Validates that all required environment variables are properly loaded.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import settings

def validate_environment_variables():
    """Validate all environment variables are properly loaded"""
    
    print("🔍 Psychology Booking System - Environment Variables Validation")
    print("=" * 70)
    
    # Track validation results
    missing_vars = []
    loaded_vars = []
    
    # Define all expected variables with their descriptions
    env_vars = {
        # Database Configuration
        'supabase_url': ('SUPABASE_URL', 'Supabase database URL'),
        'supabase_key': ('SUPABASE_KEY', 'Supabase anon key'),
        'supabase_service_key': ('SUPABASE_SERVICE_KEY', 'Supabase service role key'),
        
        # JWT Configuration
        'jwt_secret_key': ('JWT_SECRET_KEY', 'JWT secret key for token signing'),
        
        # Flask Configuration
        'flask_env': ('FLASK_ENV', 'Flask environment'),
        'flask_debug': ('FLASK_DEBUG', 'Flask debug mode'),
        
        # Razorpay Configuration
        'razorpay_key_id': ('RAZORPAY_KEY_ID', 'Razorpay key ID'),
        'razorpay_key_secret': ('RAZORPAY_KEY_SECRET', 'Razorpay key secret'),
        
        # SMS/Bhash Configuration
        'bhash_user': ('BHASH_USER', 'Bhash SMS user'),
        'bhash_pass': ('BHASH_PASS', 'Bhash SMS password'),
        'bhash_sender': ('BHASH_SENDER', 'Bhash SMS sender ID'),
        
        # SMTP Configuration
        'smtp_server': ('SMTP_SERVER', 'SMTP server hostname'),
        'smtp_port': ('SMTP_PORT', 'SMTP server port'),
        'smtp_user': ('SMTP_USER', 'SMTP username'),
        'smtp_password': ('SMTP_PASSWORD', 'SMTP password'),
        'smtp_from': ('SMTP_FROM', 'SMTP from address'),
        
        # Admin Configuration
        'admin_email': ('ADMIN_EMAIL', 'Admin email address'),
        'admin_password': ('ADMIN_PASSWORD', 'Admin password'),
        
        # Application Settings
        'debug': ('DEBUG', 'Application debug mode'),
        'page_size': ('PAGE_SIZE', 'Default pagination size'),
    }
    
    print("\n📋 Environment Variables Status:")
    print("-" * 70)
    
    for attr_name, (env_name, description) in env_vars.items():
        try:
            value = getattr(settings, attr_name)
            if value is not None and value != "":
                # Mask sensitive values
                if any(sensitive in env_name.lower() for sensitive in ['password', 'secret', 'key']):
                    display_value = f"{'*' * min(len(str(value)), 20)}... (masked)"
                else:
                    display_value = str(value)
                
                print(f"✅ {env_name:<25} = {display_value}")
                loaded_vars.append(env_name)
            else:
                print(f"❌ {env_name:<25} = NOT SET")
                missing_vars.append(env_name)
                
        except AttributeError:
            print(f"⚠️  {env_name:<25} = ATTRIBUTE NOT FOUND")
            missing_vars.append(env_name)
    
    print("\n" + "=" * 70)
    print(f"📊 Summary:")
    print(f"   ✅ Loaded: {len(loaded_vars)} variables")
    print(f"   ❌ Missing: {len(missing_vars)} variables")
    
    if missing_vars:
        print(f"\n⚠️  Missing Variables:")
        for var in missing_vars:
            print(f"   - {var}")
    
    # Test database connection
    print(f"\n🔗 Database Connection Test:")
    print("-" * 70)
    
    try:
        from src.config import get_supabase_client
        client = get_supabase_client()
        
        # Test a simple query
        result = client.table('users').select('count', count='exact').limit(1).execute()
        print(f"✅ Supabase connection successful!")
        print(f"   Database accessible and responsive")
        
    except Exception as e:
        print(f"❌ Supabase connection failed: {str(e)}")
    
    print("\n" + "=" * 70)
    
    if missing_vars:
        print("❌ Environment validation FAILED - Please check missing variables")
        return False
    else:
        print("✅ Environment validation PASSED - All variables loaded successfully!")
        return True

if __name__ == "__main__":
    success = validate_environment_variables()
    sys.exit(0 if success else 1)
