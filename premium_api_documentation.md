# Premium and License API Documentation

This document outlines the APIs used for handling Google Play purchases and checking a user's premium status from any source.

---

## 1. Verify Google Play Purchase

This endpoint verifies a purchase made through the Google Play Store and grants the user premium access. The backend automatically detects plan details based on the product ID.

- **Endpoint:** `/api/verify_purchase`
- **Method:** `POST`
- **Authentication:** Required (User's JWT token)

### Supported Product IDs

The backend supports the following product IDs configured in `PLAN_CONFIG`:

| Product ID        | Plan Type | Validity Days | Description           |
|-------------------|-----------|---------------|-----------------------|
| `premium_30_days` | premium   | 30            | Premium plan for 30 days |
| `premium_90_days` | premium   | 90            | Premium plan for 90 days |
| `ultra_30_days`   | ultra     | 30            | Ultra plan for 30 days   |
| `ultra_365_days`  | ultra     | 365           | Ultra plan for 1 year    |

### Request Body

The client application must send the following data after a successful Google Play purchase:

```json
{
  "user_id": 123,
  "purchaseToken": "a_long_and_unique_token_from_google",
  "productId": "premium_30_days"
}
```

| Field           | Type    | Required | Description                                                                 |
|-----------------|---------|----------|-----------------------------------------------------------------------------|
| `user_id`       | Integer | Yes      | The ID of the user who made the purchase                                    |
| `purchaseToken` | String  | Yes      | The unique token provided by Google Play after a successful purchase       |
| `productId`     | String  | Yes      | Must match one of the supported product IDs in the table above             |

### Processing Flow

1. **Validation**: Validates all required fields and checks if `productId` exists in `PLAN_CONFIG`
2. **Google Authentication**: Obtains access token using service account credentials
3. **Purchase Verification**: Verifies the purchase with Google Play Developer API
4. **Database Update**: Updates user record with plan details, expiry date, and purchase token

### Success Response (200 OK)

```json
{
  "success": true,
  "data": {
    "status": "success",
    "expiry_date": "2025-10-15T13:30:00+00:00"
  }
}
```

### Error Responses

| Status Code | Error Type | Description |
|-------------|------------|-------------|
| **400** | Bad Request | Missing required fields or invalid `productId` |
| **401** | Unauthorized | Invalid or missing JWT token |
| **500** | Internal Server Error | Google API communication failure or database error |
| **502** | Bad Gateway | Failed to communicate with Google Play API |

#### Example Error Response (Invalid Product ID)
```json
{
  "success": false,
  "error": "Invalid productId: invalid_product",
  "code": 400
}
```

---

## 2. Universal Premium Status Check

This is the primary endpoint for checking a user's premium status. It provides a unified result, regardless of whether the user purchased via Google Play or redeemed a license code.

- **Endpoint:** `/api/check_premium/<user_id>`
- **Method:** `GET`
- **Authentication:** Required (User's JWT token)

### URL Parameters

| Parameter | Type    | Description                      |
|-----------|---------|----------------------------------|
| `user_id` | Integer | The ID of the user to check.     |

### Success Response (200 OK)

#### For a Premium User (from Google Play)
```json
{
  "success": true,
  "data": {
    "is_premium": true,
    "plan_type": "premium",
    "expiry_date": "2025-10-09T16:00:00+00:00",
    "source": "google_play"
  }
}
```

#### For a Premium User (from a License Code)
```json
{
  "success": true,
  "data": {
    "is_premium": true,
    "plan_type": "ultra",
    "expiry_date": "2025-12-08T12:00:00+00:00",
    "source": "license"
  }
}
```

#### For a Non-Premium User
```json
{
  "success": true,
  "data": {
    "is_premium": false,
    "plan_type": null,
    "expiry_date": null,
    "source": null
  }
}
```

---

## 3. Legacy License Validity Check (Updated)

This endpoint was originally for checking license codes but has been **updated to function as a universal premium status checker** for the currently authenticated user. It now provides the exact same functionality and response as `/api/check_premium/<user_id>`.

- **Endpoint:** `/api/license/check-validity`
- **Method:** `GET`
- **Authentication:** Required (User's JWT token)

### Success Response (200 OK)

The response format is identical to the one for `/api/check_premium/<user_id>`, returning the user's current premium status from any source.
