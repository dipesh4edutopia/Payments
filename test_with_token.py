import requests
import json

# Test the psychologist codes endpoint with your admin token
url = "http://127.0.0.1:8080/api/admin/psychologist-codes/generate"
headers = {
    "Content-Type": "application/json",
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VySWQiOjEzLCJ1c2VyX2lkIjoxMywicm9sZSI6ImFkbWluIiwiZXhwIjoxNzU1MjgyMTg5fQ.a_EAHjoINl6B7TLst6HJddOoFQRtZcI08FFHKchEqoc"
}
payload = {"count": 5}

try:
    response = requests.post(url, json=payload, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 404:
        print("404 Error - Route not found")
    elif response.status_code == 200:
        print("✓ Endpoint working correctly")
    else:
        print(f"Status: {response.status_code}")
        
except Exception as e:
    print(f"Error: {e}")
    print("Make sure the server is running on http://127.0.0.1:8080")
