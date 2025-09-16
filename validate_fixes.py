#!/usr/bin/env python3
"""
Validation script to test the critical bug fixes implemented in the psychology booking system.
This script checks that the database schema fixes and code updates are working correctly.
"""

import os
import sys
import logging
from datetime import datetime

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_database_connection():
    """Test database connection and schema"""
    try:
        from src.database_config import get_supabase_client
        supabase = get_supabase_client()
        
        # Test basic connection
        result = supabase.table('users').select('id').limit(1).execute()
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False

def test_user_schema_fixes():
    """Test that user schema fixes are working"""
    try:
        from src.database_config import get_supabase_client
        supabase = get_supabase_client()
        
        # Test that we can query mobile_number and credits fields
        result = supabase.table('users').select('id, mobile_number, credits').limit(1).execute()
        logger.info("✅ User schema fixes validated - mobile_number and credits fields accessible")
        return True
    except Exception as e:
        logger.error(f"❌ User schema validation failed: {e}")
        return False

def test_credit_functions():
    """Test credit management functions"""
    try:
        from src.userController import get_user_credits, update_user_credits
        logger.info("✅ Credit functions imported successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Credit function import failed: {e}")
        return False

def test_error_handling():
    """Test error handling utilities"""
    try:
        from src.utils.error_handler import (
            ValidationError, NotFoundError, DatabaseError, 
            with_error_handling, validate_required_fields
        )
        
        # Test validation function
        try:
            validate_required_fields({}, ['required_field'])
            logger.error("❌ Validation should have failed")
            return False
        except ValidationError:
            logger.info("✅ Error handling validation working correctly")
            return True
    except Exception as e:
        logger.error(f"❌ Error handling test failed: {e}")
        return False

def test_controller_imports():
    """Test that controllers can be imported without errors"""
    try:
        from src.userController import login_user, register_user
        from src.psychologistController import create_psychologist, get_psychologist_by_id
        from src.BookingController import create_booking, send_bhash_sms
        logger.info("✅ All controller imports successful")
        return True
    except Exception as e:
        logger.error(f"❌ Controller import failed: {e}")
        return False

def main():
    """Run all validation tests"""
    logger.info("🔍 Starting validation of psychology booking system fixes...")
    
    tests = [
        ("Database Connection", test_database_connection),
        ("User Schema Fixes", test_user_schema_fixes),
        ("Credit Functions", test_credit_functions),
        ("Error Handling", test_error_handling),
        ("Controller Imports", test_controller_imports)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 Running test: {test_name}")
        try:
            if test_func():
                passed += 1
            else:
                logger.error(f"❌ Test failed: {test_name}")
        except Exception as e:
            logger.error(f"❌ Test error in {test_name}: {e}")
    
    logger.info(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All critical fixes validated successfully!")
        return 0
    else:
        logger.error(f"⚠️  {total - passed} tests failed. Please review the fixes.")
        return 1

if __name__ == "__main__":
    exit(main())
