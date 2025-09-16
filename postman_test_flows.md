# Postman API Test Flows

This document outlines the step-by-step flows for testing the Psychology Booking System API using Postman. Each flow is designed to test a specific feature from the perspective of the relevant user roles.

**Note**: Before starting, ensure you have the JWT tokens for an `admin`, a `psychologist`, and a `user`.

---

## 1. Availability Management

This flow tests the creation, management, and viewing of psychologist availability.

### Roles Involved:
- **Admin**: Populates initial availability.
- **Psychologist**: Manages their own schedule.
- **User/Admin**: Views available slots.

### Step 1: Admin Populates Availability

1.  **Request**: `POST /api/availability/populate-n-days`
2.  **Authorization**: Use the **Admin** JWT token.
3.  **Body** (raw, JSON):
    ```json
    {
        "days": 7
    }
    ```
4.  **Expected Result**: A `201 Created` response with a count of slots created. If slots for the next 7 days already exist, it will return `slots_created: 0`, which is expected.

### Step 2: User/Psychologist Views Availability

1.  **Request**: `GET /api/availability/next-7-days`
2.  **Authorization**: Use a **User**, **Psychologist**, or **Admin** JWT token.
3.  **Expected Result**: A `200 OK` response containing a list of `availability_slots` for the next 7 days.
    *   **Test Variation (Psychologist ID)**: As a User/Admin, test filtering for a specific psychologist: `GET /api/availability/next-7-days?psychologist_id=<psychologist_id>`.
    *   **Test Variation (Start Date)**: Test the new feature by providing a custom start date: `GET /api/availability/next-7-days?start_date=YYYY-MM-DD`.

### Step 3: Psychologist Manages Their Schedule

**Note**: For these steps, use the **Psychologist** JWT token. You will also need a specific `slot_id` from the response in Step 2.

1.  **Toggle a Day Off**:
    *   **Request**: `PATCH /api/availability/toggle-day`
    *   **Body** (raw, JSON):
        ```json
        {
            "date": "2025-08-18", // Use a future date within the populated range
            "status": "Unavailable"
        }
        ```
    *   **Expected Result**: `200 OK` with a count of `slots_updated`.

2.  **Toggle a Time Segment (e.g., Morning)**:
    *   **Request**: `PATCH /api/availability/toggle-segment`
    *   **Body** (raw, JSON):
        ```json
        {
            "date": "2025-08-19", // Use another future date
            "segment": "morning", // morning, afternoon, or evening
            "status": "Break"
        }
        ```
    *   **Expected Result**: `200 OK` with a count of `slots_updated`.

3.  **Toggle a Single Slot**:
    *   **Request**: `PATCH /api/availability/toggle-slot`
    *   **Body** (raw, JSON):
        ```json
        {
            "slot_id": "<slot_id_from_step_2>",
            "status": "Unavailable"
        }
        ```
    *   **Expected Result**: `200 OK` with the updated slot details.

### Step 4: Verify Changes

- After each action in Step 3, repeat the request from Step 2 (`GET /api/availability/next-7-days`) to confirm that the `availability_status` of the relevant slots has been updated correctly.

---

## 2. Booking Management

This flow tests the complete booking lifecycle: creating, viewing, rescheduling, and canceling an appointment.

### Prerequisites:
- An `availability_slot_id` for an available slot, obtained from the Availability Management flow.

### Roles Involved:
- **User**: Creates and manages their own bookings.
- **Psychologist**: Views their scheduled bookings.
- **Admin**: Views all bookings in the system.

### Step 1: User Books a Slot

1.  **Request**: `POST /api/bookings/book`
2.  **Authorization**: Use the **User** JWT token.
3.  **Body** (raw, JSON):
    ```json
    {
        "slot_id": "<availability_slot_id>"
    }
    ```
4.  **Expected Result**: A `201 Created` response with the details of the new booking. Save the `booking_id` from the response for the next steps.

### Step 2: Verify Booking Creation

1.  **User Views Their Bookings**:
    *   **Request**: `GET /api/bookings/my-bookings`
    *   **Authorization**: Use the **User** JWT token.
    *   **Expected Result**: `200 OK` with a list of bookings containing the one just created.

2.  **Psychologist Views Their Bookings**:
    *   **Request**: `GET /api/bookings/psychologist-bookings`
    *   **Authorization**: Use the **Psychologist** JWT token (for the psychologist who owned the slot).
    *   **Expected Result**: `200 OK` with a list of bookings containing the new booking.

3.  **Admin Views All Bookings**:
    *   **Request**: `GET /api/bookings`
    *   **Authorization**: Use the **Admin** JWT token.
    *   **Expected Result**: `200 OK` with a list of all bookings in the system, including the new one.

### Step 3: User Checks Reschedule Cost

1.  **Request**: `GET /api/bookings/check-reschedule-cost/<booking_id>`
2.  **Authorization**: Use the **User** JWT token.
3.  **Expected Result**: A `200 OK` response detailing the `reschedule_fee`. This should be `0` if the booking is more than 48 hours away.

### Step 4: User Reschedules Booking

**Note**: You will need a new, available `slot_id` for the reschedule.

1.  **Request**: `PATCH /api/bookings/reschedule/<booking_id>`
2.  **Authorization**: Use the **User** JWT token.
3.  **Body** (raw, JSON):
    ```json
    {
        "new_start_time": "<iso_timestamp_of_new_slot>" // e.g., 2025-08-20T10:00:00Z
    }
    ```
4.  **Expected Result**: `200 OK` with a success message. The booking status should now be `Rescheduled`.

### Step 5: User Cancels Booking

1.  **Request**: `PATCH /api/bookings/cancel/<booking_id>`
2.  **Authorization**: Use the **User** JWT token.
3.  **Expected Result**: `200 OK` with a success message. The booking status should now be `Cancelled`.

### Step 6: Verify Final Status

- After rescheduling or canceling, repeat the requests from Step 2 to confirm that the booking's `status` and other details have been updated correctly for all relevant roles.

---

## 3. User Management & Authentication

This flow tests the user lifecycle, including registration, verification, login, and profile management.

### Roles Involved:
- **New User**: A user who does not yet have an account.
- **Registered User**: An existing user.

### Step 1: Register a New User

1.  **Request**: `POST /api/users/register`
2.  **Authorization**: No token required.
3.  **Body** (raw, JSON):
    ```json
    {
        "username": "newtestuser",
        "email": "newtestuser@example.com",
        "password": "a-strong-password",
        "phone_number": "+1234567890"
    }
    ```
4.  **Expected Result**: A `201 Created` response with a success message. The user is created but not yet verified.

### Step 2: Verify User with OTP

**Note**: This step assumes an OTP is sent to the user's phone/email and you have a way to retrieve it for testing.

1.  **Request**: `POST /api/users/verify-otp`
2.  **Authorization**: No token required.
3.  **Body** (raw, JSON):
    ```json
    {
        "phone_number": "+1234567890",
        "otp": "<the_otp_code>"
    }
    ```
4.  **Expected Result**: `200 OK` with a success message and JWT tokens (`access_token`, `refresh_token`).

### Step 3: User Login

1.  **Request**: `POST /api/users/login`
2.  **Authorization**: No token required.
3.  **Body** (raw, JSON):
    ```json
    {
        "email": "newtestuser@example.com",
        "password": "a-strong-password"
    }
    ```
4.  **Expected Result**: `200 OK` with a new set of JWT tokens.

### Step 4: Get User Profile

1.  **Request**: `GET /api/users/profile`
2.  **Authorization**: Use the **access_token** from the login step.
3.  **Expected Result**: `200 OK` with the user's profile information.

### Step 5: Update User Profile

1.  **Request**: `PATCH /api/users/profile`
2.  **Authorization**: Use the **access_token**.
3.  **Body** (raw, JSON):
    ```json
    {
        "username": "updatedtestuser"
    }
    ```
4.  **Expected Result**: `200 OK` with the updated profile information.

---

## 4. Psychologist Management

This flow tests features specific to the psychologist role, such as profile management, earnings, and breaks.

### Roles Involved:
- **Psychologist**: The primary actor for all steps.
- **Admin**: Can view psychologist details (not explicitly tested in this flow but implied).

### Step 1: Psychologist Views Their Profile

1.  **Request**: `GET /api/psychologists/profile`
2.  **Authorization**: Use the **Psychologist** JWT token.
3.  **Expected Result**: `200 OK` with the psychologist's detailed profile information, including specialties and experience.

### Step 2: Psychologist Updates Their Profile

1.  **Request**: `PATCH /api/psychologists/profile`
2.  **Authorization**: Use the **Psychologist** JWT token.
3.  **Body** (raw, JSON):
    ```json
    {
        "specialties": ["Anxiety", "Depression", "Trauma"],
        "experience_years": 6
    }
    ```
4.  **Expected Result**: `200 OK` with the updated psychologist profile.

### Step 3: Psychologist Manages Breaks

1.  **Add a Break**:
    *   **Request**: `POST /api/psychologists/breaks`
    *   **Authorization**: Use the **Psychologist** JWT token.
    *   **Body** (raw, JSON):
        ```json
        {
            "start_time": "2025-09-20T14:00:00Z",
            "end_time": "2025-09-20T15:00:00Z",
            "reason": "Personal Appointment"
        }
        ```
    *   **Expected Result**: `201 Created` with the details of the new break.

2.  **View All Breaks**:
    *   **Request**: `GET /api/psychologists/breaks`
    *   **Authorization**: Use the **Psychologist** JWT token.
    *   **Expected Result**: `200 OK` with a list of all scheduled breaks.

### Step 4: Psychologist Views Earnings

1.  **Request**: `GET /api/psychologists/earnings`
2.  **Authorization**: Use the **Psychologist** JWT token.
3.  **Expected Result**: `200 OK` with a summary of total, monthly, and due earnings.

---

## 5. Admin Management

This flow tests features specific to the admin role, focusing on system-wide oversight.

### Roles Involved:
- **Admin**: The primary actor for all steps.

### Step 1: Admin Views All Users

1.  **Request**: `GET /api/admin/users`
2.  **Authorization**: Use the **Admin** JWT token.
3.  **Expected Result**: `200 OK` with a complete list of all users in the system.

### Step 2: Admin Views All Psychologists

1.  **Request**: `GET /api/admin/psychologists`
2.  **Authorization**: Use the **Admin** JWT token.
3.  **Expected Result**: `200 OK` with a complete list of all psychologists and their details.

### Step 3: Admin Views All Bookings

1.  **Request**: `GET /api/admin/bookings`
2.  **Authorization**: Use the **Admin** JWT token.
3.  **Expected Result**: `200 OK` with a complete list of all bookings in the system.

### Step 4: Admin Views Transactions

1.  **Request**: `GET /api/admin/transactions`
2.  **Authorization**: Use the **Admin** JWT token.
3.  **Expected Result**: `200 OK` with a list of all admin transactions, showing earnings from rescheduled or cancelled bookings.
