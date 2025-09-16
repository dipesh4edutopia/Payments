# Availability API Documentation

This document provides comprehensive documentation for all availability-related APIs in the Psychology Booking System.

## Table of Contents
1. [Authentication & Authorization](#authentication--authorization)
2. [Core Availability APIs](#core-availability-apis)
3. [Bulk Operations](#bulk-operations)
4. [Toggle Operations](#toggle-operations)
5. [Break Management APIs](#break-management-apis)
6. [Error Handling](#error-handling)
7. [Data Models](#data-models)

## Authentication & Authorization

All availability APIs require JWT authentication. Different endpoints have specific role requirements:
- **Psychologist**: Can manage their own availability
- **Admin**: Can perform bulk operations and view all availability
- **User**: Can view availability for booking purposes

## Core Availability APIs

### 1. Create Availability Slot
**Endpoint:** `POST /api/availability`  
**Authentication:** Required (Psychologist only)  
**Summary:** Creates a new availability slot for the authenticated psychologist.

#### Request Body
```json
{
  "time_slot": "2025-08-15T10:00:00+05:30",
  "availability_status": "Available"
}
```

#### Parameters
- `time_slot` (required): ISO 8601 timestamp with timezone
- `availability_status` (required): One of `"Available"`, `"Unavailable"`, `"Break"`

#### Response
```json
{
  "success": true,
  "message": "Availability slot created successfully",
  "data": {
    "id": "uuid",
    "psychologist_id": "uuid",
    "time_slot": "2025-08-15T10:00:00+05:30",
    "availability_status": "Available",
    "created_at": "2025-08-15T05:30:00Z"
  }
}
```

#### Use Cases
- Psychologists creating custom availability slots
- Adding specific time slots outside regular schedules
- Manual availability management

---

### 2. Get Availability by Psychologist ID
**Endpoint:** `GET /api/availability/{psychologist_id}`  
**Authentication:** Required (User, Admin, Psychologist)  
**Summary:** Retrieves availability slots for a specific psychologist with optional filtering.

#### Path Parameters
- `psychologist_id` (required): UUID of the psychologist

#### Query Parameters
- `start_date` (optional): Filter start date (YYYY-MM-DD format)
- `end_date` (optional): Filter end date (YYYY-MM-DD format)
- `status` (optional): Filter by status (`"Available"`, `"Unavailable"`, `"Break"`)

#### Example Request
```
GET /api/availability/123e4567-e89b-12d3-a456-426614174000?start_date=2025-08-15&end_date=2025-08-22&status=Available
```

#### Response
```json
{
  "success": true,
  "message": "Availability retrieved successfully",
  "data": {
    "psychologist_id": "123e4567-e89b-12d3-a456-426614174000",
    "count": 25,
    "availability_slots": [
      {
        "id": "uuid",
        "psychologist_id": "uuid",
        "time_slot": "2025-08-15T10:00:00+05:30",
        "availability_status": "Available",
        "created_at": "2025-08-15T05:30:00Z"
      }
    ]
  }
}
```

#### Use Cases
- Users browsing available appointment slots
- Admin viewing psychologist schedules
- Psychologists reviewing their own availability

---

### 3. Update Availability Status
**Endpoint:** `PATCH /api/availability/{availability_id}`  
**Authentication:** Required (Psychologist only)  
**Summary:** Updates the status of a specific availability slot owned by the authenticated psychologist.

#### Path Parameters
- `availability_id` (required): UUID of the availability slot

#### Request Body
```json
{
  "availability_status": "Unavailable"
}
```

#### Parameters
- `availability_status` (required): New status (`"Available"`, `"Unavailable"`, `"Break"`)

#### Response
```json
{
  "success": true,
  "message": "Availability status updated successfully",
  "data": {
    "id": "uuid",
    "psychologist_id": "uuid",
    "time_slot": "2025-08-15T10:00:00+05:30",
    "availability_status": "Unavailable",
    "updated_at": "2025-08-15T06:00:00Z"
  }
}
```

#### Use Cases
- Psychologists marking slots as unavailable
- Changing break times to available slots
- Quick status updates for individual slots

---

### 4. Delete Availability Slot
**Endpoint:** `DELETE /api/availability/{availability_id}`  
**Authentication:** Required (Psychologist only)  
**Summary:** Permanently deletes an availability slot owned by the authenticated psychologist.

#### Path Parameters
- `availability_id` (required): UUID of the availability slot to delete

#### Response
```json
{
  "success": true,
  "message": "Availability slot deleted successfully"
}
```

#### Use Cases
- Removing incorrectly created slots
- Cleaning up old availability data
- Canceling specific time slots

---

### 5. Get Next 7 Days Availability
**Endpoint:** `GET /api/availability/next-7-days`  
**Authentication:** Required (User, Admin, Psychologist)  
**Summary:** Retrieves availability for the next 7 days. For psychologists, shows their own availability; for others, requires psychologist_id parameter.

#### Query Parameters
- `start_date` (optional): Starting date (YYYY-MM-DD), defaults to today
- `psychologist_id` (required for non-psychologists): UUID of the psychologist

#### Example Request
```
GET /api/availability/next-7-days?start_date=2025-08-15&psychologist_id=123e4567-e89b-12d3-a456-426614174000
```

#### Response
```json
{
  "success": true,
  "data": {
    "availability_slots": [
      {
        "id": "uuid",
        "psychologist_id": "uuid",
        "time_slot": "2025-08-15T10:00:00+05:30",
        "availability_status": "Available"
      }
    ],
    "psychologist_id": "uuid",
    "date_range": {
      "start": "2025-08-15",
      "end": "2025-08-22"
    }
  }
}
```

#### Use Cases
- Dashboard views showing upcoming availability
- Weekly schedule planning
- Quick availability overview

---

## Bulk Operations

### 6. Populate Availability for All Psychologists
**Endpoint:** `POST /api/availability/populate-n-days`  
**Authentication:** Required (Admin only)  
**Summary:** Creates availability slots for all psychologists for a specified number of days, excluding weekends and holidays.

#### Request Body
```json
{
  "days": 30
}
```

#### Parameters
- `days` (optional): Number of days to create slots for (1-365, defaults to 30)

#### Response
```json
{
  "success": true,
  "message": "Created 1200 availability slots for all psychologists",
  "data": {
    "slots_created": 1200,
    "psychologists_count": 5,
    "days": 30
  }
}
```

#### Business Logic
- Creates slots from 9:00 AM to 6:00 PM in 30-minute intervals
- Skips weekends (Saturday & Sunday)
- Skips holidays (checks holidays table)
- Only creates slots that don't already exist
- All slots are created with "Available" status

#### Use Cases
- Initial system setup
- Bulk availability creation for new time periods
- Administrative schedule management

---

## Toggle Operations

### 7. Toggle Single Availability Slot
**Endpoint:** `PATCH /api/availability/toggle-slot`  
**Authentication:** Required (Psychologist only)  
**Summary:** Changes the status of a specific availability slot.

#### Request Body
```json
{
  "slot_id": "uuid",
  "status": "Unavailable"
}
```

#### Parameters
- `slot_id` (required): UUID of the slot to toggle
- `status` (required): New status for the slot

#### Response
```json
{
  "success": true,
  "message": "Slot uuid toggled to Unavailable",
  "data": {
    "slot_id": "uuid",
    "previous_status": "Available",
    "new_status": "Unavailable"
  }
}
```

#### Use Cases
- Quick individual slot status changes
- Real-time availability updates
- Fine-grained schedule control

---

### 8. Toggle Availability Segment
**Endpoint:** `PATCH /api/availability/toggle-segment`  
**Authentication:** Required (Psychologist only)  
**Summary:** Changes availability status for a time segment (morning, afternoon, evening) on a specific date.

#### Request Body
```json
{
  "date": "2025-08-15",
  "segment": "morning",
  "status": "Break"
}
```

#### Parameters
- `date` (required): Target date (YYYY-MM-DD)
- `segment` (required): Time segment (`"morning"`, `"afternoon"`, `"evening"`)
- `status` (required): New status for all slots in the segment

#### Time Segments
- **Morning**: 09:00:00 - 12:00:00
- **Afternoon**: 12:00:00 - 18:00:00
- **Evening**: 18:00:00 - 21:00:00

#### Response
```json
{
  "success": true,
  "message": "Successfully set morning for 2025-08-15 to Break",
  "data": {
    "psychologist_id": "uuid",
    "date": "2025-08-15",
    "segment": "morning",
    "new_status": "Break",
    "slots_updated": 6
  }
}
```

#### Use Cases
- Setting lunch breaks for afternoon
- Marking morning unavailable for personal appointments
- Bulk segment management

---

### 9. Toggle Full Day Availability
**Endpoint:** `PATCH /api/availability/toggle-day`  
**Authentication:** Required (Psychologist only)  
**Summary:** Sets availability status for an entire day (all slots from 00:00 to 23:59).

#### Request Body
```json
{
  "date": "2025-08-15",
  "status": "Unavailable"
}
```

#### Parameters
- `date` (required): Target date (YYYY-MM-DD)
- `status` (required): New status for all slots on that day

#### Response
```json
{
  "success": true,
  "message": "Successfully set availability for 2025-08-15 to Unavailable",
  "data": {
    "psychologist_id": "uuid",
    "date": "2025-08-15",
    "new_status": "Unavailable",
    "slots_updated": 18
  }
}
```

#### Use Cases
- Marking vacation days
- Setting public holidays as unavailable
- Emergency schedule changes

---

## Break Management APIs

### 10. Get Psychologist Breaks
**Endpoint:** `GET /api/break`  
**Authentication:** Required (Psychologist only)  
**Summary:** Retrieves all breaks for a specific psychologist.

#### Query Parameters
- `psychologist_id` (required): UUID of the psychologist

#### Example Request
```
GET /api/break?psychologist_id=123e4567-e89b-12d3-a456-426614174000
```

#### Response
```json
{
  "success": true,
  "message": "Psychologist breaks retrieved successfully",
  "data": {
    "breaks": [
      {
        "id": "uuid",
        "psychologist_id": "uuid",
        "start_time": "12:00:00",
        "end_time": "13:00:00",
        "break_date": "2025-08-15",
        "created_at": "2025-08-15T05:30:00Z"
      }
    ],
    "psychologist_id": "uuid"
  }
}
```

#### Use Cases
- Viewing scheduled breaks
- Break schedule management
- Administrative oversight

---

### 11. Add Psychologist Break
**Endpoint:** `POST /api/break/add`  
**Authentication:** Required (Psychologist only)  
**Summary:** Creates a new break period for a psychologist.

#### Request Body
```json
{
  "psychologist_id": "uuid",
  "start_time": "12:00:00",
  "end_time": "13:00:00",
  "break_date": "2025-08-15"
}
```

#### Parameters
- `psychologist_id` (required): UUID of the psychologist
- `start_time` (required): Break start time (HH:MM:SS)
- `end_time` (required): Break end time (HH:MM:SS)
- `break_date` (required): Date of the break (YYYY-MM-DD)

#### Response
```json
{
  "success": true,
  "message": "Break added successfully",
  "data": {
    "id": "uuid",
    "psychologist_id": "uuid",
    "start_time": "12:00:00",
    "end_time": "13:00:00",
    "break_date": "2025-08-15",
    "created_at": "2025-08-15T05:30:00Z"
  }
}
```

#### Use Cases
- Scheduling lunch breaks
- Adding personal time blocks
- Creating recurring break patterns

---

### 12. Delete Psychologist Break
**Endpoint:** `DELETE /api/break/delete`  
**Authentication:** Required (Psychologist only)  
**Summary:** Removes a scheduled break.

#### Request Body
```json
{
  "break_id": "uuid"
}
```

#### Parameters
- `break_id` (required): UUID of the break to delete

#### Response
```json
{
  "success": true,
  "message": "Break deleted successfully"
}
```

#### Use Cases
- Canceling scheduled breaks
- Adjusting break schedules
- Emergency schedule changes

---

## Error Handling

All APIs use consistent error response format:

```json
{
  "success": false,
  "error": {
    "type": "ValidationError",
    "message": "Detailed error description"
  }
}
```

### Common Error Types
- **ValidationError**: Invalid input data or missing required fields
- **NotFoundError**: Requested resource doesn't exist or not authorized
- **DatabaseError**: Database operation failed
- **AuthenticationError**: Invalid or missing JWT token

### HTTP Status Codes
- `200`: Success
- `201`: Created successfully
- `400`: Bad Request (validation errors)
- `401`: Unauthorized (authentication required)
- `403`: Forbidden (insufficient permissions)
- `404`: Not Found
- `500`: Internal Server Error

---

## Data Models

### Availability Slot
```json
{
  "id": "uuid",
  "psychologist_id": "uuid",
  "time_slot": "2025-08-15T10:00:00+05:30",
  "availability_status": "Available|Unavailable|Break",
  "created_at": "2025-08-15T05:30:00Z",
  "updated_at": "2025-08-15T06:00:00Z"
}
```

### Psychologist Break
```json
{
  "id": "uuid",
  "psychologist_id": "uuid",
  "start_time": "12:00:00",
  "end_time": "13:00:00",
  "break_date": "2025-08-15",
  "created_at": "2025-08-15T05:30:00Z"
}
```

---

## API Usage Examples

### Example 1: Creating Weekly Schedule
```bash
# 1. Create availability slots for a psychologist
curl -X POST /api/availability \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"time_slot": "2025-08-15T10:00:00+05:30", "availability_status": "Available"}'

# 2. Set afternoon as break time
curl -X PATCH /api/availability/toggle-segment \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"date": "2025-08-15", "segment": "afternoon", "status": "Break"}'
```

### Example 2: Bulk Operations
```bash
# Admin creating 30 days of availability for all psychologists
curl -X POST /api/availability/populate-n-days \
  -H "Authorization: Bearer <admin_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"days": 30}'
```

### Example 3: Viewing Availability
```bash
# Get next 7 days availability for a psychologist
curl -X GET "/api/availability/next-7-days?psychologist_id=uuid&start_date=2025-08-15" \
  -H "Authorization: Bearer <jwt_token>"
```

---

## Best Practices

1. **Time Zone Handling**: Always use ISO 8601 format with timezone information
2. **Bulk Operations**: Use admin endpoints for initial setup and bulk changes
3. **Error Handling**: Always check the `success` field in responses
4. **Authentication**: Include JWT token in all requests
5. **Date Formats**: Use YYYY-MM-DD for dates and HH:MM:SS for times
6. **Status Values**: Use exact case-sensitive values: "Available", "Unavailable", "Break"

---

## Rate Limiting & Performance

- Bulk operations are limited to admin users only
- Individual slot operations are optimized for real-time updates
- Date range queries are indexed for performance
- Maximum date range for queries is recommended to be 90 days

---

*Last Updated: August 29, 2025*
