import requests
import json

# Test the psychologist codes endpoint
try:
    response = requests.post(
        'http://127.0.0.1:8080/api/admin/psychologist-codes/generate',
        json={'count': 5},
        headers={'Content-Type': 'application/json'}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
