# Postman API Testing Guide - License & Premium APIs

## Base URL
```
http://localhost:5000
```

## Authentication
Most endpoints require JWT authentication. Include in headers:
```
Authorization: Bearer <your_jwt_token>
```

## 1. User Authentication APIs

### Register User
```
POST /api/users/register
Content-Type: application/json

{
  "email": "test@example.com",
  "password": "testpass123",
  "username": "testuser"
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 123,
      "email": "test@example.com",
      "username": "testuser"
    }
  },
  "message": "User registered successfully"
}
```

### Login User
```
POST /api/users/login
Content-Type: application/json

{
  "email": "test@example.com",
  "password": "testpass123"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
      "id": 123,
      "email": "test@example.com",
      "username": "testuser",
      "role": "user"
    }
  },
  "message": "Login successful"
}
```

## 2. License APIs

### Create Single License (Admin Only)
```
POST /api/license/create-license
Authorization: Bearer <admin_jwt_token>
Content-Type: application/json

{
  "email": "user@example.com",
  "license_type": "premium",
  "validity_days": 30
}
```

**Response (201):**
```json
{
  "success": true,
  "data": {
    "license_code": "ABC123DEF456",
    "email": "user@example.com",
    "license_type": "premium",
    "validity_days": 30,
    "expires_at": "2024-02-15T10:30:00Z"
  },
  "message": "License created successfully"
}
```

### Create Multiple Licenses (Admin Only)
```
POST /api/license/create-licenses
Authorization: Bearer <admin_jwt_token>
Content-Type: application/json

{
  "emails": ["user1@example.com", "user2@example.com"],
  "license_type": "premium",
  "validity_days": 30,
  "count": 2
}
```

### Redeem License Code
```
POST /api/license/redeem
Authorization: Bearer <user_jwt_token>
Content-Type: application/json

{
  "license_code": "ABC123DEF456"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "license_type": "premium",
    "expires_at": "2024-02-15T10:30:00Z",
    "user_id": 123
  },
  "message": "License redeemed successfully"
}
```

**Error Response (400):**
```json
{
  "success": false,
  "message": "Valid license code is required"
}
```

**Error Response (404):**
```json
{
  "success": false,
  "message": "User with ID 0 not found in database. Please ensure you're logged in with a valid account.",
  "code": "user_not_found",
  "debug": {
    "user_id": 0,
    "user_id_type": "<class 'int'>",
    "response": "data=[] count=None"
  }
}
```

### Check License Validity
```
GET /api/license/check-validity
Authorization: Bearer <user_jwt_token>
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "is_premium": true,
    "premium_type": "premium",
    "expires_at": "2024-02-15T10:30:00Z",
    "source": "license"
  }
}
```

### Get License Details (Admin Only)
```
GET /api/license/details/<license_code>
Authorization: Bearer <admin_jwt_token>
```

### Get All Licenses (Admin Only)
```
GET /api/licenses
Authorization: Bearer <admin_jwt_token>
```

## 3. Premium APIs

### Check Premium Status
```
GET /api/check_premium/<user_id>
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "is_premium": true,
    "premium_type": "premium",
    "expires_at": "2024-02-15T10:30:00Z",
    "source": "license"
  }
}
```

### Verify Google Play Purchase
```
POST /api/verify_purchase
Authorization: Bearer <user_jwt_token>
Content-Type: application/json

{
  "user_id": "123",
  "purchaseToken": "google_play_purchase_token",
  "productId": "premium_30_days",
  "packageName": "com.yourapp.package"
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "purchase_verified": true,
    "premium_updated": true,
    "expires_at": "2024-02-15T10:30:00Z"
  },
  "message": "Purchase verified and premium status updated"
}
```

## 4. Common Error Responses

### Authentication Required (401)
```json
{
  "success": false,
  "message": "User not authenticated",
  "debug": "user object: {}"
}
```

### Insufficient Permissions (403)
```json
{
  "success": false,
  "message": "Insufficient permissions"
}
```

### Validation Error (400)
```json
{
  "success": false,
  "message": "Valid license code is required"
}
```

### User Not Found (404)
```json
{
  "success": false,
  "message": "User with ID 0 not found in database. Please ensure you're logged in with a valid account.",
  "code": "user_not_found"
}
```

## 5. Testing Flow in Postman

### Step 1: Register a Test User
1. Use the register endpoint to create a test user
2. Save the user details

### Step 2: Login and Get Token
1. Use the login endpoint with the test user credentials
2. Extract the JWT token from the response
3. Save it as a Postman environment variable

### Step 3: Test License Flow
1. Create a license (requires admin token)
2. Redeem the license with user token
3. Check premium status

### Step 4: Test Premium Status
1. Check premium status before redemption
2. Check premium status after redemption
3. Verify the expiration date

## 6. Plan Configuration
Available product IDs for Google Play purchases:
- `premium_30_days`: Premium for 30 days
- `premium_90_days`: Premium for 90 days  
- `ultra_30_days`: Ultra for 30 days
- `ultra_365_days`: Ultra for 365 days

## 7. License Types
- `premium`: Standard premium features
- `ultra`: Enhanced premium features

## 8. Troubleshooting

### "User with ID 0 not found" Error
This error occurs when:
1. The JWT token is invalid or expired
2. The user ID extraction from token fails
3. The user doesn't exist in the database

**Solution:** Ensure you're using a valid, fresh JWT token from the login response.

### "Valid license code is required" Error
This occurs when:
1. License code is empty or null
2. License code format is invalid
3. License code doesn't exist in database

**Solution:** Use a valid license code from the create-license endpoint.