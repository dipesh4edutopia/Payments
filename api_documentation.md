# API Documentation for Final Testing

This document lists all the API endpoints for the psychology booking system.

## User Management (`/api/users`)

*   **POST** `/api/users/register`: Register a new user.
*   **POST** `/api/users/login`: Login a user.
*   **GET** `/api/users/phone/<phone>`: Get user by phone number. (Requires: `admin`)
*   **PUT** `/api/users/<user_id>`: Update a user. (Requires: `user` or `admin`)
*   **DELETE** `/api/users/<user_id>`: Delete a user. (Requires: `user` or `admin`)

## Psychologist Management (`/api/psychologists`)

*   **POST** `/api/psychologists`: Create a new psychologist profile. (Requires: `admin` or `psychologist`)
*   **GET** `/api/psychologists`: Get all psychologists. (Requires: `user`, `admin`, or `psychologist`)
*   **GET** `/api/psychologists/<psychologist_id>`: Get psychologist details. (Requires: `user`, `admin`, or `psychologist`)
*   **PUT** `/api/psychologists/<psychologist_id>`: Update psychologist details. (Requires: `admin` or `psychologist`)
*   **DELETE** `/api/psychologists/<psychologist_id>`: Delete a psychologist. (Requires: `admin`)
*   **GET** `/api/psychologists/language`: Get a list of psychologist languages. (Requires: `user`, `admin`, or `psychologist`)
*   **GET** `/api/psychologists/type`: Get a list of psychologist types. (Requires: `user`, `admin`, or `psychologist`)

## Psychologist Codes (`/psychologist-codes`)

*   **POST** `/generate`: Generate new psychologist codes. (Requires: `admin`)
*   **GET** `/available`: Get available psychologist codes. (Requires: `admin`)
*   **GET** `/used`: Get used psychologist codes. (Requires: `admin`)
*   **GET** `/export`: Export psychologist codes. (Requires: `admin`)
*   **POST** `/validate`: Validate a psychologist code. (Requires: authenticated user)

## Payments (`/api/payments`)

*   **POST** `/api/payments/create-order`: Create a new payment order. (Requires: `user`)
*   **POST** `/api/payments/verify-payment`: Verify a payment. (Requires: `user`)
*   **GET** `/api/payments/user/<user_id>`: Get all payments for a user. (Requires: `user` or `admin`)
*   **GET** `/api/payments/<payment_id>`: Get payment details. (Requires: `user` or `admin`)
*   **GET** `/api/payments`: Get all payments. (Requires: `admin`)
*   **GET** `/api/payments/export`: Export all payments. (Requires: `admin`)

## OTP (`/api/otp`)

*   **POST** `/api/otp/send`: Send an OTP to a user's phone.
*   **POST** `/api/otp/verify`: Verify an OTP from a user's phone.
*   **POST** `/api/otp/send-email`: Send an OTP to a user's email.
*   **POST** `/api/otp/verify-email`: Verify an OTP from a user's email.

## License (`/api/licenses`)

*   **POST** `/api/licenses`: Create a new license. (Requires: `admin`)
*   **GET** `/api/licenses`: Get all licenses. (Requires: `admin`)
*   **GET** `/api/licenses/<license_id>`: Get license details. (Requires: `admin`)
*   **PUT** `/api/licenses/<license_id>`: Update a license. (Requires: `admin`)
*   **DELETE** `/api/licenses/<license_id>`: Delete a license. (Requires: `admin`)

## Holidays (`/api/holidays`)

*   **POST** `/api/holidays`: Create a new holiday. (Requires: `admin`)
*   **GET** `/api/holidays`: Get all holidays. (Requires: `admin` or `psychologist`)
*   **GET** `/api/holidays/<holiday_id>`: Get holiday details. (Requires: `admin` or `psychologist`)
*   **PUT** `/api/holidays/<holiday_id>`: Update a holiday. (Requires: `admin`)
*   **DELETE** `/api/holidays/<holiday_id>`: Delete a holiday. (Requires: `admin`)

## Direct Routes

*   **GET** `/`: Index route.
*   **GET** `/test-db`: Test database connection.
*   **GET** `/test-logging`: Test logging.

## Breaks (`/api/breaks` and `/api/break`)

*   **POST** `/api/breaks`: Create a new break. (Requires: `psychologist`)
*   **GET** `/api/breaks`: Get all breaks for a psychologist. (Requires: `psychologist`)
*   **GET** `/api/breaks/<break_id>`: Get break details. (Requires: `psychologist`)
*   **PUT** `/api/breaks/<break_id>`: Update a break. (Requires: `psychologist`)
*   **DELETE** `/api/breaks/<break_id>`: Delete a break. (Requires: `psychologist`)

## Booking (`/api/bookings`)

*   **POST** `/api/bookings`: Create a new booking. (Requires: `user`)
*   **GET** `/api/bookings/user/<user_id>`: Get all bookings for a user. (Requires: `user` or `admin`)
*   **GET** `/api/bookings/psychologist/<psychologist_id>`: Get all bookings for a psychologist. (Requires: `psychologist` or `admin`)
*   **GET** `/api/bookings/<booking_id>`: Get booking details. (Requires: `user`, `psychologist`, or `admin`)
*   **PUT** `/api/bookings/<booking_id>/cancel`: Cancel a booking. (Requires: `user` or `admin`)

## Availability (`/api/availability`)

*   **POST** `/api/availability`: Create a new availability slot. (Requires: `psychologist`)
*   **GET** `/api/availability`: Get all availabilities. (Requires: `admin`)
*   **GET** `/api/availability/psychologist/<psychologist_id>`: Get all availability for a psychologist. (Requires: `user`, `admin`, or `psychologist`)
*   **GET** `/api/availability/<availability_id>`: Get availability details. (Requires: `psychologist` or `admin`)
*   **PUT** `/api/availability/<availability_id>`: Update an availability slot. (Requires: `psychologist`)
*   **DELETE** `/api/availability/<availability_id>`: Delete an availability slot. (Requires: `psychologist`)
*   **POST** `/api/availability/populate-n-days`: Populate availability for N days for all psychologists. (Requires: `admin`)
*   **GET** `/api/availability/next-7-days`: Get availability for the next 7 days. (Requires: `user`, `admin`, or `psychologist`)
*   **PATCH** `/api/availability/toggle-day`: Toggle availability for a full day. (Requires: `psychologist`)
*   **PATCH** `/api/availability/toggle-segment`: Toggle availability for a segment. (Requires: `psychologist`)
*   **PATCH** `/api/availability/toggle-slot`: Toggle availability for a slot. (Requires: `psychologist`)

## Admin (`/api/admin`)

*   **GET** `/api/admin/users`: Get all users. (Requires: `admin`)
*   **GET** `/api/admin/psychologists`: Get all psychologists. (Requires: `admin`)
*   **GET** `/api/admin/bookings`: Get all bookings. (Requires: `admin`)
*   **GET** `/api/admin/payments`: Get all payments. (Requires: `admin`)
*   **GET** `/api/admin/stats`: Get system statistics. (Requires: `admin`)
*   **GET** `/api/admin/logs`: Get system logs. (Requires: `admin`)
*   **POST** `/api/admin/users/<user_id>/verify`: Verify a user. (Requires: `admin`)
*   **POST** `/api/admin/psychologists/<psychologist_id>/verify`: Verify a psychologist. (Requires: `admin`)

---

# Detailed API Specifications

This section documents each endpoint with method, path, auth, roles, headers, params, request/response bodies, and examples. It reflects the actual code in `src/routes/` and blueprint registration in `src/index.py`.

Notes:

- __Auth header__: Most protected endpoints require `Authorization: Bearer <JWT>`.
- __Roles__: Enforced via `role_required()` decorators where present.
- __Pagination__: Admin list endpoints support `?page=<int>&per_page=<int>`.
- __Date format__: ISO8601 strings unless otherwise stated.

## Direct/Health

- __GET__ `/` — Health check.
  - Auth: none
  - Response 200
    ```json
    {"status":"healthy","service":"psychology_booking_system"}
    ```

- __GET__ `/_ah/warmup` — App Engine warmup.
  - Auth: none
  - Response 200 empty

- __GET__ `/api/health` — API health.
  - Auth: none
  - Response 200
    ```json
    {"status":"healthy","service":"psychology_booking_system","version":"2.0"}
    ```

## Users (`src/routes/user.py`)

- __POST__ `/api/users/register`
  - Auth: none
  - Request Body
    ```json
    {
      "username": "jdoe",
      "email": "jdoe@example.com",
      "password": "Secret@123",
      "role": "psychologist",               
      "psychologist_code": "CODE-ABC123"   
    }
    ```
  - Responses
    - 201
      ```json
      {
        "success": true,
        "message": "Registration successful. Please check your email for verification.",
        "code": "verification_required"
      }
      ```
    - 400 validation error
      ```json
      {"success": false, "error": "...", "code": "validation_error"}
      ```
    - 409 duplicate user
      ```json
      {"success": false, "error": "Username 'jdoe' is already taken.", "code": "duplicate_user"}
      ```

- __POST__ `/api/users/login`
  - Auth: none
  - Request Body
    ```json
    { "email": "jdoe@example.com", "password": "Secret@123", "psychologist_id": "<optional-uuid>" }
    ```
  - Response 200
    ```json
    {
      "success": true,
      "message": "Login successful",
      "data": { "token": "<JWT>", "user": { "id": "...", "email": "jdoe@example.com", "role": "user" } }
    }
    ```

- __GET__ `/api/users/phone/{phone}`
  - Auth: Bearer
  - Roles: admin
  - Path Params: `phone`
  - Response 200
    ```json
    {"success": true, "message": "User found", "data": { "id": "...", "email": "...", "username": "..." }}
    ```

- __PUT__ `/api/users/{user_id}`
  - Auth: Bearer
  - Roles: user, admin
  - Path Params: `user_id`
  - Request Body (allowed fields)
    ```json
    {"email": "new@example.com", "password": "NewSecret@123", "is_verified": true, "role": "user", "mobile_number": "+91...", "username": "newname"}
    ```
    Note: Some fields like `credits` exist in code but may not exist in DB schema.
  - Response 200
    ```json
    {"message": "User updated successfully", "user": {"id": "...", "email": "new@example.com"}}
    ```

- __DELETE__ `/api/users/{user_id}`
  - Auth: Bearer
  - Roles: user, admin
  - Path Params: `user_id`
  - Response 200
    ```json
    {"message": "User deleted successfully"}
    ```

## Psychologists (`src/routes/psychologist.py`)

- __POST__ `/api/psychologists`
  - Auth: Bearer
  - Roles: admin, psychologist
  - Request Body (min)
    ```json
    {"name": "Dr. Smith", "languages": ["English"], "psychologist_type": ["clinical"], "user_id": "<uuid>"}
    ```
  - Response 201
    ```json
    {"success": true, "message": "Psychologist created successfully", "data": {"id": "...", "name": "Dr. Smith"}}
    ```

- __GET__ `/api/psychologists/{psychologist_id}`
  - Auth: Bearer
  - Roles: user, admin, psychologist
  - Path Params: `psychologist_id`
  - Response 200: profile

- __PUT__ `/api/psychologists/{psychologist_id}`
  - Auth: Bearer
  - Roles: admin
  - Request Body: partial fields to update
  - Response 200
    ```json
    {"success": true, "message": "Psychologist updated successfully", "data": {"id": "..."}}
    ```

- __DELETE__ `/api/psychologists/{psychologist_id}`
  - Auth: Bearer
  - Roles: admin
  - Response 200
    ```json
    {"success": true, "message": "Psychologist deleted successfully"}
    ```

- __GET__ `/api/psychologists/language`
  - Auth: Bearer
  - Roles: user, admin, psychologist
  - Query: `language` (required), `lastDocId` (optional)
  - Response 200
    ```json
    {"success": true, "data": {"psychologists": [ {"id": "...", "name": "..."} ], "lastVisibleId": "..."}}
    ```

- __GET__ `/api/psychologists/type`
  - Auth: Bearer
  - Roles: user, admin, psychologist
  - Query: `type` (required), `lastDocId` (optional)
  - Response 200 similar to above

## Availability (`src/routes/availability.py`)

- __POST__ `/api/availability`
  - Auth: Bearer
  - Roles: psychologist
  - Request Body
    ```json
    {"time_slot": "2025-08-15T10:00:00+05:30", "availability_status": "Available"}
    ```
  - Response 201
    ```json
    {"success": true, "message": "Availability slot created successfully", "data": {"id": "...", "psychologist_id": "...", "time_slot": "...", "availability_status": "Available"}}
    ```

- __GET__ `/api/availability/{psychologist_id}`
  - Auth: Bearer
  - Roles: user, admin, psychologist
  - Query: `start_date` (YYYY-MM-DD), `end_date` (YYYY-MM-DD), `status` in [Available, Unavailable, Break]
  - Response 200
    ```json
    {"success": true, "message": "Availability retrieved successfully", "data": {"psychologist_id": "...", "count": 10, "availability_slots": [ {"id": "...", "time_slot": "...", "availability_status": "Available"} ]}}
    ```

- __PATCH__ `/api/availability/{availability_id}`
  - Auth: Bearer
  - Roles: psychologist
  - Request Body
    ```json
    {"availability_status": "Break"}
    ```
  - Response 200
    ```json
    {"success": true, "message": "Availability status updated successfully", "data": {"id": "...", "availability_status": "Break"}}
    ```

- __DELETE__ `/api/availability/{availability_id}`
  - Auth: Bearer
  - Roles: psychologist
  - Response 200
    ```json
    {"success": true, "message": "Availability slot deleted successfully"}
    ```

- __POST__ `/api/availability/populate-n-days`
  - Auth: Bearer
  - Roles: admin
  - Request Body
    ```json
    {"days": 30}
    ```
  - Response 201
    ```json
    {"success": true, "message": "Created X availability slots for all psychologists", "data": {"slots_created": 1200, "psychologists_count": 10, "days": 30}}
    ```

- __GET__ `/api/availability/next-7-days`
  - Auth: Bearer
  - Roles: user, admin, psychologist
  - Query: `start_date` optional (YYYY-MM-DD). For non-psychologist roles, `psychologist_id` query param is required.
  - Response 200
    ```json
    {"success": true, "data": {"availability_slots": [ {"id": "...", "time_slot": "..."} ], "psychologist_id": "...", "date_range": {"start": "2025-08-15", "end": "2025-08-22"}}}
    ```

- __PATCH__ `/api/availability/toggle-day`
  - Auth: Bearer
  - Roles: psychologist

- __PATCH__ `/api/availability/toggle-segment`
  - Auth: Bearer
  - Roles: psychologist

- __PATCH__ `/api/availability/toggle-slot`
  - Auth: Bearer
  - Roles: psychologist

- Break helpers (same blueprint):
  - __GET__ `/api/break` — list breaks (psychologist)
  - __POST__ `/api/break/add` — add break (psychologist)
  - __DELETE__ `/api/break/delete` — delete break (psychologist)
  - For `/api/break/add` Request Body
    ```json
    {"psychologist_id": "<uuid>", "start_time": "10:00", "end_time": "10:30", "break_date": "2025-08-20"}
    ```

## Breaks (`src/routes/breaks.py` and `src/routes/break.py`)

- __POST__ `/api/breaks/add` — add a break
  - Auth: Bearer; Role: psychologist
  - Request Body
    ```json
    {"day_of_week": "Monday", "time_slot": "10:00"}
    ```
  - Response 201
    ```json
    {"success": true, "data": {"break": {"id": "..."}, "slots_updated": 8}, "message": "Break added successfully. Updated 8 existing availability slots to 'Break' status."}
    ```
- __GET__ `/api/breaks` — list breaks
  - Auth: Bearer; Role: psychologist
  - Response 200
    ```json
    {"success": true, "data": [ {"id": "...", "day_of_week": "Monday", "time_slot": "10:00"} ]}
    ```
- __DELETE__ `/api/breaks/delete/{break_id}` — delete a break
  - Auth: Bearer; Role: psychologist
  - Response 200
    ```json
    {"success": true, "message": "Break deleted successfully. Reset 8 slots from 'Break' to 'Available' status.", "data": {"slots_reset": 8}}
    ```
- Duplicate/simple variant exists under `/api/break/*` with same role requirements.

## Bookings (`src/routes/booking.py`)

- __POST__ `/api/bookings`
  - Auth: Bearer; Roles: user, admin
  - Request Body
    ```json
    {
      "user_id": "<uuid>",
      "psychologist_id": "<uuid>",
      "booking_date": "2025-08-20",
      "start_time": "2025-08-20T10:00:00Z",
      "end_time": "2025-08-20T10:30:00Z",
      "payment": {"amount": 1000}
    }
    ```
  - Response 201
    ```json
    {"message": "Booking created", "booking": {"id": "...", "status": "Booked", "payment": {"amount": 1000}}}
    ```

- __GET__ `/api/bookings/user/{user_id}`
  - Auth: Bearer; Roles: user, admin
  - Response 200
    ```json
    {"bookings": [ {"bookingId": "...", "psychologist_name": "Dr. Smith", "date": "2025-08-20", "time": "10:00:00", "payment": 1000, "status": "Booked"} ]}
    ```

- __GET__ `/api/bookings/check-refund-eligibility/{booking_id}`
  - Auth: Bearer; Roles: user, admin
  - Response 200
    ```json
    {"message": "Booking is eligible for refund.", "booking_id": "...", "booking_start_time": "...", "current_time": "...", "hours_until_session": 72.5, "refundable": true}
    ```

- __GET__ `/api/bookings/check-reschedule-cost/{booking_id}`
  - Auth: Bearer; Roles: user, admin
  - Response 200
    ```json
    {"message": "Rescheduling is free (more than 48 hours in advance)", "reschedule_fee": 0, "refundable": true}
    ```

- __PATCH__ `/api/bookings/cancel-user/{booking_id}`
  - Auth: Bearer; Roles: user, admin
  - Response 200
    ```json
    {"message": "Booking cancelled successfully. Refund eligible will be done in 14 working days.", "refundable": true}
    ```

- __PATCH__ `/api/bookings/cancel-psy/{booking_id}`
  - Auth: Bearer; Role: psychologist
  - Response: similar cancellation response (implementation not shown here)

- __PATCH__ `/api/bookings/reschedule-user/{booking_id}`
  - Auth: Bearer; Roles: user, admin
  - Request Body
    ```json
    {"new_start_time": "2025-08-21T10:00:00Z"}
    ```
  - Response 200
    ```json
    {"message": "Booking rescheduled for free", "reschedule_fee": 0, "psychologist_credited": 0, "synept_admin_credited": 0}
    ```

- __GET__ `/api/bookings/process-completed-bookings`
  - Auth: Bearer; Role: admin
  - Response 201
    ```json
    {"message": "✅ No bookings to process at this time."}
    ```

- Comments/attendance:
  - __PATCH__ `/api/bookings/add-psy-comment/{booking_id}` (psychologist)
  - __PATCH__ `/api/bookings/add-user-comment/{booking_id}` (user, admin)
  - __PATCH__ `/api/bookings/mark-present/{booking_id}` (psychologist)

- Webhook helper:
  - __POST__ `/api/webhook` — Razorpay webhook receiver used by booking controller

## Payments (`src/routes/payments.py`)

- __POST__ `/api/payments/create-order`
  - Auth: Bearer
  - Request Body
    ```json
    {"amount": 1000, "currency": "INR", "receipt": "order-123"}
    ```
  - Response 201
    ```json
    {"success": true, "message": "Payment order created successfully", "data": {"order_id": "order_9A33XWu170gUtm", "amount": 100000, "currency": "INR", "key_id": "rzp_test_..."}}
    ```

- __GET__ `/api/payments/status/{payment_id}`
  - Auth: Bearer
  - Response 200
    ```json
    {"success": true, "message": "Payment status retrieved successfully", "data": {"id": "pay_...", "status": "captured", "amount": 100000}}
    ```

- __POST__ `/api/payments/webhook`
  - Auth: none (Razorpay)
  - Header: `X-Razorpay-Signature`
  - Validates signature with `RAZORPAY_WEBHOOK_SECRET`
  - Body: Razorpay webhook payload
  - Responses: `{ "status": "success" }` or error JSON

- __GET__ `/api/payments`
  - Auth: Bearer; Role: admin
  - Query: `page`, `per_page`
  - Response 200
    ```json
    {"success": true, "message": "Payments retrieved successfully", "data": {"payments": [ {"id": "pay_..."} ], "pagination": {"page": 1, "per_page": 10, "total": 25, "total_pages": 3}}}
    ```

## Psychologist Codes (Admin) (`src/routes/psychologist_codes.py`)

Blueprint is registered with prefix: `/api/admin/psychologist-codes`.

- __POST__ `/api/admin/psychologist-codes/generate`
  - Auth: Bearer; Role: admin
  - Request Body
    ```json
    {"count": 10}
    ```
  - Response 201
    ```json
    {"success": true, "data": {"count": 10, "sample_codes": ["ABC123", "DEF456"]}}
    ```

- __GET__ `/api/admin/psychologist-codes/available`
  - Auth: Bearer; Role: admin
  - Query: `page`, `per_page`

- __GET__ `/api/admin/psychologist-codes/used`
  - Auth: Bearer; Role: admin
  - Query: `page`, `per_page`

- __GET__ `/api/admin/psychologist-codes/export`
  - Auth: Bearer; Role: admin
  - Response 200
    ```json
    {"success": true, "data": {"count": 100, "codes": ["..."]}}
    ```

- __POST__ `/api/admin/psychologist-codes/validate`
  - Auth: Bearer
  - Request Body
    ```json
    {"code": "ABC123"}
    ```
  - Response 200
    ```json
    {"success": true, "data": {"is_valid": true, "code_info": {"code": "ABC123"}}, "message": "Valid"}
    ```

## OTP (`src/routes/otp.py`)

- __POST__ `/api/otp/send`
  - Auth: none
  - Request Body
    ```json
    {"email": "jdoe@example.com"}
    ```
  - Response 200/201
    ```json
    {"success": true, "message": "OTP sent"}
    ```

- __POST__ `/api/otp/verify`
  - Auth: none
  - Request Body
    ```json
    {"email": "jdoe@example.com", "otp_code": "123456"}
    ```
  - Response 200
    ```json
    {"success": true, "message": "Email verified"}
    ```

- Admin helpers:
  - __POST__ `/api/admin/otp/get` — Auth: Bearer; Role: admin
  - __POST__ `/api/admin/otp/resend` — Auth: Bearer; Role: admin

## Licenses (`src/routes/license.py`)

- __POST__ `/api/license/create-licenses` — Auth: Bearer; Role: admin
  - Request Body
    ```json
    {"license_type": "premium", "count": 2, "emails": ["a@example.com", "b@example.com"], "validity_days": 365}
    ```
  - Response 201
    ```json
    {"success": true, "message": "2 license codes created successfully", "data": {"licenses": [{"license_code": "..."}], "count": 2}}
    ```
- __POST__ `/api/license/create-license` — Auth: Bearer; Role: admin
  - Request Body
    ```json
    {"license_type": "ultra", "email": "a@example.com", "validity_days": 730}
    ```
  - Response 201: created license JSON
- __POST__ `/api/license/redeem` — Auth: Bearer
  - Request Body
    ```json
    {"license_code": "ABCD1234EFGH5678"}
    ```
  - Response 200
    ```json
    {"success": true, "message": "License redeemed successfully", "data": {"license_code": "...", "license_type": "premium", "user_email": "..."}}
    ```
- __POST__ `/api/license/check-validity` — Auth: Bearer
- __GET__ `/api/license/details/{license_code}` — Auth: Bearer; Role: admin
  - Path Params
    ```json
    {"license_code": "..."}
    ```
  - Response 200
    ```json
    {"success": true, "data": {"license_code": "...", "license_type": "premium", "user_email": "..."}}
    ```
- __GET__ `/api/licenses` — Auth: Bearer; Role: admin
  - Query
    ```json
    {"page": 1, "per_page": 10}
    ```
  - Response 200
    ```json
    {"success": true, "data": {"licenses": [{"license_code": "..."}], "pagination": {"page": 1, "per_page": 10, "total": 25, "total_pages": 3}}}
    ```

## Holidays (`src/routes/holidays.py`)

- __GET__ `/api/holidays` — public list
  - Response 200
    ```json
    {"holidays": [{"date": "2025-12-25", "description": "Christmas"}]}
    ```

- __POST__ `/api/holidays` — Auth: Bearer; Role: admin
  - Request Body
    ```json
    {"date": "2025-12-25", "description": "Christmas"}
    ```
  - Response 201
    ```json
    {"success": true, "data": {"date": "2025-12-25", "description": "Christmas"}}
    ```

- __DELETE__ `/api/holidays/{holiday_id}` — Auth: Bearer; Role: admin
  - Path Params
    ```json
    {"holiday_id": "..."}
    ```
  - Response 200
    ```json
    {"success": true, "message": "Holiday deleted successfully"}
    ```

## Admin (`src/routes/admin.py`)

- __GET__ `/api/admin/transactions` — list; Auth: Bearer; Role: admin; `page`, `per_page`
- __GET__ `/api/admin/transactions/{transaction_id}` — get; Auth: Bearer; Role: admin
- __GET__ `/api/admin/refunds` — list; Auth: Bearer; Role: admin; `page`, `per_page`
- __GET__ `/api/admin/refunds/{refund_id}` — get; Auth: Bearer; Role: admin
- __GET__ `/api/admin/users` — list; Auth: Bearer; Role: admin; `page`, `per_page`
- __GET__ `/api/admin/psychologists` — list; Auth: Bearer; Role: admin; `page`, `per_page`
- __GET__ `/api/admin/bookings` — list; Auth: Bearer; Role: admin; `page`, `per_page`, `status`

Endpoints such as `/api/admin/stats`, `/api/admin/logs`, and user/psychologist verify actions are not present in the current `src/routes/admin.py`. If needed, we can add them and update docs accordingly.

---

## Common Error Responses

- 400 ValidationError: `{ "error": "..." }`
- 401 Unauthorized: missing/invalid token
- 403 Forbidden: insufficient role
- 404 Not Found
- 500 Internal Server Error
