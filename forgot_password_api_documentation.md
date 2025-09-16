# Forgot Password API Documentation

This document provides a detailed overview of the forgot password functionality, which allows users to securely reset their password if they have forgotten it.

## High-Level Flow

The password reset process is a two-step mechanism designed to be secure and user-friendly:

1.  **Step 1: Request Password Reset**: The user requests a password reset by providing their email address. The system generates a secure One-Time Password (OTP) and sends it to the user's registered email.

2.  **Step 2: Reset Password with OTP**: The user provides the received OTP along with their new password to finalize the reset process.

---

## API Endpoints

### 1. Request a Password Reset

This endpoint initiates the password reset process by generating and sending an OTP.

-   **URL**: `/api/password/forgot`
-   **Method**: `POST`
-   **Description**: A user submits their email to request a password reset code. To prevent email enumeration attacks, this endpoint will **always** return a `200 OK` success response, regardless of whether the email exists in the database. An OTP is only generated and sent if the user account is found.

#### Request Body (JSON)

```json
{
  "email": "user@example.com"
}
```

-   `email` (string, required): The email address of the user requesting the password reset.

#### Responses

-   **200 OK (Success)**: Returned in all cases. The message informs the user that an email has been sent *if* an account with that email exists.

    ```json
    {
        "success": true,
        "message": "If an account exists for this email, an OTP has been sent."
    }
    ```

-   **400 Bad Request (Validation Error)**: Returned if the request payload is invalid.

    ```json
    {
        "success": false,
        "error": "Email is required",
        "code": "validation_error"
    }
    ```

### 2. Reset Password

This endpoint validates the OTP and updates the user's password.

-   **URL**: `/api/password/reset`
-   **Method**: `POST`
-   **Description**: The user submits the OTP they received, their email, and a new password. The system validates the OTP and, if successful, updates the user's password hash in the database.

#### Request Body (JSON)

```json
{
  "email": "user@example.com",
  "otp_code": "123456",
  "new_password": "MyNewSecurePassword123"
}
```

-   `email` (string, required): The user's email address.
-   `otp_code` (string, required): The 6-digit OTP sent to the user's email.
-   `new_password` (string, required): The user's desired new password.

#### Responses

-   **200 OK (Success)**: Returned when the password has been successfully reset.

    ```json
    {
        "success": true,
        "message": "Password has been reset successfully. You can now log in."
    }
    ```

-   **400 Bad Request (Validation Error)**: Returned if the OTP is invalid, expired, or already used, or if the request payload is incomplete.

    ```json
    {
        "success": false,
        "error": "Invalid or expired OTP",
        "code": "validation_error"
    }
    ```

---

## Security Considerations

-   **Email Enumeration Protection**: The `/api/password/forgot` endpoint is designed to prevent attackers from discovering which emails are registered in the system by always returning a generic success response.
-   **OTP Security**: OTPs are randomly generated, have a short expiration time (10 minutes), and can only be used once.
-   **Password Hashing**: New passwords are not stored in plaintext. They are securely hashed using the `pbkdf2:sha256` algorithm before being saved to the database.
