import os
import sys
import pytest
import json
from datetime import datetime, timedelta
import jwt
from dotenv import load_dotenv

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Load environment variables
dotenv_path = os.path.join(project_root, '.env')
load_dotenv(dotenv_path=dotenv_path, verbose=True)

# Import the app
from src.index import app

# Test configuration
BASE_URL = "http://localhost:5000/api"
JWT_SECRET = os.getenv('JWT_SECRET')

# Test data - replace with actual test data
TEST_PSYCHOLOGIST_ID = os.getenv('TEST_PSYCHOLOGIST_ID', '550e8400-e29b-41d4-a716-446655440000')
TEST_AVAILABILITY_ID = None  # Will be set during tests

def create_test_token(user_id, role='psychologist'):
    """Generate a JWT token for testing"""
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

class TestAvailabilityEndpoints:
    @classmethod
    def setup_class(cls):
        """Setup test data"""
        cls.psychologist_token = create_test_token(TEST_PSYCHOLOGIST_ID, 'psychologist')
        cls.headers = {
            'Authorization': f'Bearer {cls.psychologist_token}',
            'Content-Type': 'application/json'
        }
        # Create a test client
        app.config['TESTING'] = True
        cls.client = app.test_client()

    def test_1_get_availability(self):
        """Test getting availability for psychologist"""
        response = self.client.get(
            f"{BASE_URL}/availability/psychologist/{TEST_PSYCHOLOGIST_ID}",
            headers=self.headers
        )
        
        assert response.status_code == 200
        result = response.get_json()
        assert result['success'] is True
        assert 'data' in result
        assert 'availability_slots' in result['data']
        
        # If there are existing slots, save one for testing
        global TEST_AVAILABILITY_ID
        if result['data']['availability_slots']:
            TEST_AVAILABILITY_ID = result['data']['availability_slots'][0]['id']
    
    def test_2_create_availability_slot(self):
        """Test creating a new availability slot"""
        # Create a slot for tomorrow at 10:00 AM
        slot_time = (datetime.utcnow() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
        
        data = {
            'time_slot': slot_time.isoformat(),
            'availability_status': 'Available'
        }
        
        response = self.client.post(
            f"{BASE_URL}/availability",
            data=json.dumps(data),
            headers=self.headers
        )
        
        assert response.status_code in [200, 201], f"Unexpected status code: {response.status_code}. Response: {response.data}"
        result = response.get_json()
        assert result['success'] is True
        assert 'data' in result
        assert 'id' in result['data']
        
        # Save the ID for later tests
        global TEST_AVAILABILITY_ID
        TEST_AVAILABILITY_ID = result['data']['id']
    
    @pytest.mark.skipif(TEST_AVAILABILITY_ID is None, reason="No availability ID from previous test")
    def test_3_update_availability_status(self):
        """Test updating availability status"""
        data = {
            'availability_status': 'Unavailable'
        }
        
        response = self.client.patch(
            f"{BASE_URL}/availability/{TEST_AVAILABILITY_ID}/status",
            data=json.dumps(data),
            headers=self.headers
        )
        
        assert response.status_code == 200
        result = response.get_json()
        assert result['success'] is True
        assert result['data']['availability_status'] == 'Unavailable'
    
    def test_4_populate_availability_slots(self):
        """Test populating availability slots for 7 days"""
        working_hours = {
            'monday': {'start': '09:00', 'end': '17:00'},
            'tuesday': {'start': '09:00', 'end': '17:00'},
            'wednesday': {'start': '09:00', 'end': '17:00'},
            'thursday': {'start': '09:00', 'end': '17:00'},
            'friday': {'start': '09:00', 'end': '17:00'},
            'saturday': {'start': '10:00', 'end': '15:00'},
            'sunday': {'start': '10:00', 'end': '15:00'}
        }
        
        data = {
            'working_hours': working_hours,
            'timezone': 'UTC'
        }
        
        response = self.client.post(
            f"{BASE_URL}/availability/populate-7-days",
            data=json.dumps(data),
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Unexpected status code: {response.status_code}. Response: {response.data}"
        result = response.get_json()
        assert result['success'] is True
        assert 'inserted_count' in result['data']
    
    @pytest.mark.skipif(TEST_AVAILABILITY_ID is None, reason="No availability ID from previous test")
    def test_5_delete_availability_slot(self):
        """Test deleting an availability slot"""
        response = self.client.delete(
            f"{BASE_URL}/availability/{TEST_AVAILABILITY_ID}",
            headers=self.headers
        )
        
        assert response.status_code == 200
        result = response.get_json()
        assert result['success'] is True

if __name__ == '__main__':
    pytest.main(['-v', __file__])
