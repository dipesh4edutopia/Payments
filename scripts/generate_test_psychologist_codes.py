import os
import sys
import logging
from dotenv import load_dotenv
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables from .env file in the project root
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(env_path)

from src.database_config import get_supabase_client
from src.utils.psychologist_code_utils import PsychologistCodeGenerator

def create_test_codes(count=10, validity_days=365):
    """Generate test psychologist codes for development"""
    try:
        # Get Supabase client
        supabase = get_supabase_client()
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {str(e)}")
        return
    
    # Get admin user ID (you may need to adjust this)
    admin_email = os.getenv('ADMIN_EMAIL', 'admin@example.com')
    admin_user = supabase.table('users') \
        .select('id') \
        .eq('email', admin_email) \
        .single() \
        .execute()
    
    if not admin_user.data:
        print(f"❌ Admin user with email {admin_email} not found")
        return
    
    admin_id = admin_user.data['id']
    
    # Generate codes
    codes_data = PsychologistCodeGenerator.generate_batch_codes(count, validity_days)
    
    # Prepare batch insert
    batch = [{
        'code': code_data['code'],
        'created_by': admin_id,
        'expires_at': code_data['expires_at'],
        'is_active': True
    } for code_data in codes_data]
    
    try:
        # Insert codes in batches of 100
        for i in range(0, len(batch), 100):
            result = supabase.table('psychologist_codes').insert(batch[i:i+100]).execute()
        
        # Print sample of generated codes
        print(f"✅ Successfully generated {count} psychologist codes")
        print("\nSample codes:")
        for i, code in enumerate([item['code'] for item in batch[:5]]):
            print(f"{i+1}. {code}")
            
        if count > 5:
            print(f"\n... and {count - 5} more codes")
            
    except Exception as e:
        print(f"❌ Failed to generate codes: {str(e)}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate test psychologist codes')
    parser.add_argument('--count', type=int, default=10, help='Number of codes to generate (max 1000)')
    parser.add_argument('--validity', type=int, default=365, help='Validity period in days')
    
    args = parser.parse_args()
    
    # Limit count to 1000
    count = min(max(1, args.count), 1000)
    validity_days = max(1, args.validity)
    
    print(f"Generating {count} test psychologist codes with {validity_days} days validity...")
    create_test_codes(count, validity_days)
