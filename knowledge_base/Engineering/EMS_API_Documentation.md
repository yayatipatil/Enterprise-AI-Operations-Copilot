# Employee Management System — REST API Documentation

**Version:** 2.0.0 · **Base URL:** `https://api.ems.novatech.in/v2` · **Protocol:** HTTPS only

> All requests must use TLS 1.2 or higher. Plain HTTP connections are rejected with `301 Moved Permanently`.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Authentication](#2-authentication)
   - [Login — Obtain Token](#21-login--obtain-token)
   - [Refresh Token](#22-refresh-token)
   - [Logout](#23-logout)
3. [Employees](#3-employees)
   - [List Employees](#31-list-employees)
   - [Get Employee](#32-get-employee)
   - [Create Employee](#33-create-employee)
   - [Update Employee](#34-update-employee)
   - [Partial Update Employee](#35-partial-update-employee)
   - [Delete Employee](#36-delete-employee)
4. [Attendance](#4-attendance)
   - [Clock In](#41-clock-in)
   - [Clock Out](#42-clock-out)
   - [Get Attendance Records](#43-get-attendance-records)
   - [Get Attendance Summary](#44-get-attendance-summary)
5. [Leave](#5-leave)
   - [List Leave Requests](#51-list-leave-requests)
   - [Apply for Leave](#52-apply-for-leave)
   - [Get Leave Request](#53-get-leave-request)
   - [Approve / Reject Leave](#54-approve--reject-leave)
   - [Cancel Leave Request](#55-cancel-leave-request)
   - [Get Leave Balances](#56-get-leave-balances)
6. [Pagination & Filtering](#6-pagination--filtering)
7. [Error Responses](#7-error-responses)
8. [HTTP Status Code Reference](#8-http-status-code-reference)
9. [Rate Limiting](#9-rate-limiting)
10. [Changelog](#10-changelog)

---

## 1. Overview

The EMS REST API exposes employee lifecycle management, attendance tracking, and leave management capabilities. It follows REST conventions with JSON request and response bodies.

### Request Format

| Property | Value |
|---|---|
| **Protocol** | HTTPS |
| **Request format** | `application/json` |
| **Response format** | `application/json` |
| **Date format** | ISO 8601 — `YYYY-MM-DD` |
| **DateTime format** | ISO 8601 UTC — `YYYY-MM-DDTHH:mm:ssZ` |
| **Timezone** | All timestamps stored and returned in UTC |

### Common Request Headers

```
Content-Type: application/json
Accept: application/json
Authorization: Bearer <access_token>
X-Request-ID: <uuid-v4>          # Optional — used for idempotency & tracing
```

---

## 2. Authentication

The API uses **JSON Web Tokens (JWT)** for stateless authentication. Every protected endpoint requires an `Authorization: Bearer <token>` header. Tokens are short-lived (15 minutes); use the refresh token flow to obtain a new access token without re-authenticating.

### Token Expiry

| Token | Lifetime | Storage recommendation |
|---|---|---|
| `access_token` | 15 minutes | In-memory only |
| `refresh_token` | 7 days | HttpOnly secure cookie or secure storage |

---

### 2.1 Login — Obtain Token

Authenticates a user with email and password, returning a JWT access token and a refresh token.

```
POST /auth/login
```

**Authentication required:** No

#### Request Body

```json
{
  "email": "priya.sharma@novatech.in",
  "password": "P@ssw0rd!2025"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `email` | string | ✅ | Registered employee email address |
| `password` | string | ✅ | Account password (min 8 characters) |

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJFTVAtMDAxMjMiLCJlbWFpbCI6InByaXlhLnNoYXJtYUBub3ZhdGVjaC5pbiIsInJvbGUiOiJlbXBsb3llZSIsImlhdCI6MTcxNzA0ODAwMCwiZXhwIjoxNzE3MDQ4OTAwfQ.signature",
    "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4gc2FtcGxl",
    "token_type": "Bearer",
    "expires_in": 900,
    "employee": {
      "id": "EMP-00123",
      "name": "Priya Sharma",
      "email": "priya.sharma@novatech.in",
      "role": "employee",
      "department": "Engineering"
    }
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Invalid credentials | `401 Unauthorized` | `INVALID_CREDENTIALS` |
| Account locked (5 failed attempts) | `403 Forbidden` | `ACCOUNT_LOCKED` |
| Missing required fields | `400 Bad Request` | `VALIDATION_ERROR` |

---

### 2.2 Refresh Token

Issues a new access token using a valid refresh token. The old refresh token is invalidated (token rotation).

```
POST /auth/refresh
```

**Authentication required:** No (uses refresh token instead)

#### Request Body

```json
{
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4gc2FtcGxl"
}
```

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.newtoken.signature",
    "refresh_token": "bmV3UmVmcmVzaFRva2VuU2FtcGxl",
    "token_type": "Bearer",
    "expires_in": 900
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Expired refresh token | `401 Unauthorized` | `TOKEN_EXPIRED` |
| Invalid or already-used refresh token | `401 Unauthorized` | `TOKEN_INVALID` |

---

### 2.3 Logout

Revokes the current refresh token and invalidates the session. The access token will naturally expire after its TTL.

```
POST /auth/logout
```

**Authentication required:** Yes

#### Request Body

```json
{
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4gc2FtcGxl"
}
```

#### Response `204 No Content`

```
(empty body)
```

---

## 3. Employees

All employee endpoints require a valid JWT. Write operations (POST, PUT, PATCH, DELETE) are restricted to roles `hr_manager` and `admin`. Read operations are accessible to all authenticated users, though personal data fields are redacted for `employee`-role callers querying other employees.

### Employee Object Schema

```json
{
  "id": "EMP-00123",
  "employee_code": "NVT2025-0123",
  "first_name": "Priya",
  "last_name": "Sharma",
  "email": "priya.sharma@novatech.in",
  "phone": "+91-9876543210",
  "date_of_birth": "1995-04-12",
  "date_of_joining": "2023-06-01",
  "department": {
    "id": "DEPT-001",
    "name": "Engineering & Product"
  },
  "designation": "Senior Software Engineer",
  "level": "IC3",
  "employment_type": "full_time",
  "status": "active",
  "reporting_manager": {
    "id": "EMP-00045",
    "name": "Arjun Mehta",
    "designation": "Engineering Manager"
  },
  "location": "Bengaluru",
  "work_mode": "hybrid",
  "probation_end_date": "2023-12-01",
  "created_at": "2023-06-01T09:00:00Z",
  "updated_at": "2025-01-15T14:32:00Z"
}
```

---

### 3.1 List Employees

Returns a paginated list of employees. Supports filtering and sorting.

```
GET /employees
```

**Authentication required:** Yes · **Roles:** All

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `page` | integer | `1` | Page number (1-indexed) |
| `limit` | integer | `20` | Records per page (max `100`) |
| `sort` | string | `created_at` | Sort field: `name`, `department`, `date_of_joining`, `status` |
| `order` | string | `desc` | Sort direction: `asc` or `desc` |
| `department` | string | — | Filter by department ID or name (partial match) |
| `status` | string | `active` | `active`, `inactive`, `on_leave`, `terminated` |
| `level` | string | — | Filter by level: `IC1`–`IC5`, `M1`–`M3` |
| `location` | string | — | `Bengaluru`, `Hyderabad`, `Pune`, `Chennai`, `Remote` |
| `work_mode` | string | — | `office`, `hybrid`, `remote` |
| `search` | string | — | Full-text search across name, email, and employee code |
| `joining_from` | date | — | Filter employees joining on or after this date |
| `joining_to` | date | — | Filter employees joining on or before this date |

#### Example Request

```
GET /employees?department=Engineering&status=active&level=IC3&page=1&limit=10&sort=name&order=asc
Authorization: Bearer eyJhbGciOiJSUzI1NiIs...
```

#### Response `200 OK`

```json
{
  "status": "success",
  "data": [
    {
      "id": "EMP-00123",
      "employee_code": "NVT2025-0123",
      "first_name": "Priya",
      "last_name": "Sharma",
      "email": "priya.sharma@novatech.in",
      "designation": "Senior Software Engineer",
      "level": "IC3",
      "department": {
        "id": "DEPT-001",
        "name": "Engineering & Product"
      },
      "status": "active",
      "location": "Bengaluru",
      "date_of_joining": "2023-06-01"
    },
    {
      "id": "EMP-00198",
      "employee_code": "NVT2024-0198",
      "first_name": "Rohan",
      "last_name": "Nair",
      "email": "rohan.nair@novatech.in",
      "designation": "Senior Software Engineer",
      "level": "IC3",
      "department": {
        "id": "DEPT-001",
        "name": "Engineering & Product"
      },
      "status": "active",
      "location": "Remote",
      "date_of_joining": "2024-02-15"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 10,
    "total_records": 87,
    "total_pages": 9,
    "has_next": true,
    "has_prev": false,
    "next_url": "/employees?department=Engineering&status=active&level=IC3&page=2&limit=10",
    "prev_url": null
  }
}
```

---

### 3.2 Get Employee

Retrieves a single employee record by ID.

```
GET /employees/{employee_id}
```

**Authentication required:** Yes · **Roles:** All (sensitive fields redacted for `employee` role querying others)

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `employee_id` | string | Employee unique ID (e.g., `EMP-00123`) |

#### Example Request

```
GET /employees/EMP-00123
Authorization: Bearer eyJhbGciOiJSUzI1NiIs...
```

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "id": "EMP-00123",
    "employee_code": "NVT2025-0123",
    "first_name": "Priya",
    "last_name": "Sharma",
    "email": "priya.sharma@novatech.in",
    "phone": "+91-9876543210",
    "date_of_birth": "1995-04-12",
    "date_of_joining": "2023-06-01",
    "department": {
      "id": "DEPT-001",
      "name": "Engineering & Product"
    },
    "designation": "Senior Software Engineer",
    "level": "IC3",
    "employment_type": "full_time",
    "status": "active",
    "reporting_manager": {
      "id": "EMP-00045",
      "name": "Arjun Mehta",
      "designation": "Engineering Manager"
    },
    "location": "Bengaluru",
    "work_mode": "hybrid",
    "probation_end_date": "2023-12-01",
    "created_at": "2023-06-01T09:00:00Z",
    "updated_at": "2025-01-15T14:32:00Z"
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Employee not found | `404 Not Found` | `EMPLOYEE_NOT_FOUND` |

---

### 3.3 Create Employee

Creates a new employee record. Triggers a welcome email and HRMS account provisioning.

```
POST /employees
```

**Authentication required:** Yes · **Roles:** `hr_manager`, `admin`

#### Request Body

```json
{
  "first_name": "Kavya",
  "last_name": "Reddy",
  "email": "kavya.reddy@novatech.in",
  "phone": "+91-9123456789",
  "date_of_birth": "1998-11-22",
  "date_of_joining": "2025-07-01",
  "department_id": "DEPT-001",
  "designation": "Software Engineer",
  "level": "IC2",
  "employment_type": "full_time",
  "reporting_manager_id": "EMP-00045",
  "location": "Bengaluru",
  "work_mode": "hybrid",
  "salary": {
    "basic": 60000,
    "hra": 24000,
    "special_allowance": 16000,
    "currency": "INR"
  }
}
```

| Field | Type | Required | Validation |
|---|---|---|---|
| `first_name` | string | ✅ | 2–50 characters |
| `last_name` | string | ✅ | 2–50 characters |
| `email` | string | ✅ | Valid corporate email, must be unique |
| `phone` | string | ✅ | E.164 format |
| `date_of_birth` | date | ✅ | Must be 18+ years from `date_of_joining` |
| `date_of_joining` | date | ✅ | Cannot be in the past beyond 30 days |
| `department_id` | string | ✅ | Must be a valid department ID |
| `designation` | string | ✅ | 2–100 characters |
| `level` | string | ✅ | One of `IC1`–`IC5`, `M1`–`M3` |
| `employment_type` | string | ✅ | `full_time`, `part_time`, `fixed_term`, `intern` |
| `reporting_manager_id` | string | ✅ | Must be an active employee |
| `location` | string | ✅ | Valid NovaTech office location or `Remote` |
| `work_mode` | string | ✅ | `office`, `hybrid`, `remote` |
| `salary` | object | ✅ | Basic must be positive; all sub-fields required |

#### Response `201 Created`

```json
{
  "status": "success",
  "message": "Employee created successfully. Welcome email dispatched to kavya.reddy@novatech.in.",
  "data": {
    "id": "EMP-00387",
    "employee_code": "NVT2025-0387",
    "first_name": "Kavya",
    "last_name": "Reddy",
    "email": "kavya.reddy@novatech.in",
    "phone": "+91-9123456789",
    "date_of_birth": "1998-11-22",
    "date_of_joining": "2025-07-01",
    "department": {
      "id": "DEPT-001",
      "name": "Engineering & Product"
    },
    "designation": "Software Engineer",
    "level": "IC2",
    "employment_type": "full_time",
    "status": "active",
    "reporting_manager": {
      "id": "EMP-00045",
      "name": "Arjun Mehta",
      "designation": "Engineering Manager"
    },
    "location": "Bengaluru",
    "work_mode": "hybrid",
    "probation_end_date": "2026-01-01",
    "created_at": "2025-06-29T10:15:00Z",
    "updated_at": "2025-06-29T10:15:00Z"
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Email already registered | `409 Conflict` | `EMAIL_ALREADY_EXISTS` |
| Invalid `department_id` | `422 Unprocessable Entity` | `INVALID_DEPARTMENT` |
| Invalid `reporting_manager_id` | `422 Unprocessable Entity` | `INVALID_MANAGER` |
| Validation failure | `400 Bad Request` | `VALIDATION_ERROR` |
| Insufficient permissions | `403 Forbidden` | `FORBIDDEN` |

---

### 3.4 Update Employee

Replaces all updatable fields on an employee record. Fields not included in the request body are reset to `null` where nullable.

```
PUT /employees/{employee_id}
```

**Authentication required:** Yes · **Roles:** `hr_manager`, `admin`

#### Request Body

Same schema as [Create Employee](#33-create-employee), all required fields must be present.

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Employee EMP-00123 updated successfully.",
  "data": {
    "id": "EMP-00123",
    "first_name": "Priya",
    "last_name": "Sharma",
    "designation": "Staff Engineer",
    "level": "IC4",
    "updated_at": "2025-06-29T11:45:00Z"
  }
}
```

---

### 3.5 Partial Update Employee

Updates only the provided fields on an employee record.

```
PATCH /employees/{employee_id}
```

**Authentication required:** Yes · **Roles:** `hr_manager`, `admin`; `employee` may update their own `phone` and `work_mode`

#### Request Body (example — promotion update)

```json
{
  "designation": "Staff Engineer",
  "level": "IC4",
  "reporting_manager_id": "EMP-00032"
}
```

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Employee EMP-00123 partially updated.",
  "data": {
    "id": "EMP-00123",
    "designation": "Staff Engineer",
    "level": "IC4",
    "reporting_manager": {
      "id": "EMP-00032",
      "name": "Sneha Kulkarni",
      "designation": "Senior Engineering Manager"
    },
    "updated_at": "2025-06-29T11:50:00Z"
  }
}
```

---

### 3.6 Delete Employee

Soft-deletes an employee record (sets `status` to `terminated`). Hard deletion is not supported via API; contact DBA for GDPR erasure requests.

```
DELETE /employees/{employee_id}
```

**Authentication required:** Yes · **Roles:** `admin` only

#### Request Body

```json
{
  "reason": "Voluntary resignation",
  "last_working_date": "2025-07-31",
  "exit_interview_done": true
}
```

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Employee EMP-00123 has been offboarded. Status set to 'terminated'.",
  "data": {
    "id": "EMP-00123",
    "status": "terminated",
    "last_working_date": "2025-07-31",
    "terminated_at": "2025-06-29T12:00:00Z"
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Employee already terminated | `409 Conflict` | `ALREADY_TERMINATED` |
| Employee has pending asset returns | `409 Conflict` | `PENDING_ASSET_RETURN` |

---

## 4. Attendance

Records daily clock-in and clock-out events. All times are stored in UTC; the response includes the IST equivalent for convenience. Attendance can be marked from the HRMS app (mobile biometric) or via API (for integration with physical biometric devices).

### Attendance Record Schema

```json
{
  "id": "ATT-20250629-00123",
  "employee_id": "EMP-00123",
  "date": "2025-06-29",
  "clock_in": "2025-06-29T03:30:00Z",
  "clock_in_ist": "2025-06-29T09:00:00+05:30",
  "clock_out": "2025-06-29T13:00:00Z",
  "clock_out_ist": "2025-06-29T18:30:00+05:30",
  "work_hours": 8.5,
  "break_hours": 1.0,
  "net_hours": 7.5,
  "status": "present",
  "work_mode": "office",
  "late_arrival": false,
  "early_departure": false,
  "overtime_hours": 0,
  "source": "biometric",
  "notes": null
}
```

---

### 4.1 Clock In

Records the start of an employee's work day.

```
POST /attendance/clock-in
```

**Authentication required:** Yes · **Roles:** All (employees clock themselves in; admins can clock in on behalf)

#### Request Body

```json
{
  "employee_id": "EMP-00123",
  "work_mode": "office",
  "location_coordinates": {
    "latitude": 12.9716,
    "longitude": 77.5946
  },
  "source": "mobile_app",
  "notes": "Working from main campus today"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `employee_id` | string | ✅ | Required if HR/admin clocking in on behalf; omit to use token identity |
| `work_mode` | string | ✅ | `office`, `hybrid`, `remote` |
| `location_coordinates` | object | ✅ (office/hybrid) | GPS coordinates for geo-fencing validation |
| `source` | string | ✅ | `mobile_app`, `biometric`, `web`, `api` |
| `notes` | string | ❌ | Optional note (max 200 characters) |

#### Response `201 Created`

```json
{
  "status": "success",
  "message": "Clock-in recorded at 09:00 IST.",
  "data": {
    "id": "ATT-20250629-00123",
    "employee_id": "EMP-00123",
    "date": "2025-06-29",
    "clock_in": "2025-06-29T03:30:00Z",
    "clock_in_ist": "2025-06-29T09:00:00+05:30",
    "work_mode": "office",
    "status": "in_progress",
    "late_arrival": false,
    "source": "mobile_app"
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Already clocked in today | `409 Conflict` | `ALREADY_CLOCKED_IN` |
| Outside geo-fence (office mode) | `403 Forbidden` | `OUTSIDE_GEOFENCE` |
| Employee on approved leave today | `409 Conflict` | `ON_LEAVE` |

---

### 4.2 Clock Out

Records the end of an employee's work day.

```
POST /attendance/clock-out
```

**Authentication required:** Yes · **Roles:** All

#### Request Body

```json
{
  "employee_id": "EMP-00123",
  "source": "mobile_app",
  "notes": null
}
```

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Clock-out recorded at 18:30 IST. Total work hours: 8.5 hrs.",
  "data": {
    "id": "ATT-20250629-00123",
    "employee_id": "EMP-00123",
    "date": "2025-06-29",
    "clock_in": "2025-06-29T03:30:00Z",
    "clock_in_ist": "2025-06-29T09:00:00+05:30",
    "clock_out": "2025-06-29T13:00:00Z",
    "clock_out_ist": "2025-06-29T18:30:00+05:30",
    "work_hours": 8.5,
    "break_hours": 1.0,
    "net_hours": 7.5,
    "overtime_hours": 0,
    "status": "present"
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| No active clock-in session | `409 Conflict` | `NOT_CLOCKED_IN` |

---

### 4.3 Get Attendance Records

Returns paginated attendance history for an employee.

```
GET /attendance/{employee_id}
```

**Authentication required:** Yes · **Roles:** `employee` (own records only), `hr_manager`, `admin`

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `from_date` | date | 1st of current month | Start date (inclusive) |
| `to_date` | date | Today | End date (inclusive) |
| `status` | string | — | `present`, `absent`, `late`, `half_day`, `on_leave` |
| `work_mode` | string | — | `office`, `hybrid`, `remote` |
| `page` | integer | `1` | Page number |
| `limit` | integer | `30` | Records per page (max `90`) |

#### Example Request

```
GET /attendance/EMP-00123?from_date=2025-06-01&to_date=2025-06-29&status=present
Authorization: Bearer eyJhbGciOiJSUzI1NiIs...
```

#### Response `200 OK`

```json
{
  "status": "success",
  "data": [
    {
      "id": "ATT-20250629-00123",
      "date": "2025-06-29",
      "clock_in_ist": "2025-06-29T09:00:00+05:30",
      "clock_out_ist": "2025-06-29T18:30:00+05:30",
      "net_hours": 7.5,
      "status": "present",
      "work_mode": "office",
      "late_arrival": false
    },
    {
      "id": "ATT-20250626-00123",
      "date": "2025-06-26",
      "clock_in_ist": "2025-06-26T09:18:00+05:30",
      "clock_out_ist": "2025-06-26T18:45:00+05:30",
      "net_hours": 8.45,
      "status": "late",
      "work_mode": "hybrid",
      "late_arrival": true
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 30,
    "total_records": 20,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false,
    "next_url": null,
    "prev_url": null
  }
}
```

---

### 4.4 Get Attendance Summary

Returns a monthly summary with aggregate statistics.

```
GET /attendance/{employee_id}/summary
```

**Authentication required:** Yes · **Roles:** `employee` (own only), `hr_manager`, `admin`

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `month` | integer | Current month | Month number (1–12) |
| `year` | integer | Current year | 4-digit year |

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "employee_id": "EMP-00123",
    "month": 6,
    "year": 2025,
    "working_days": 21,
    "present_days": 19,
    "absent_days": 0,
    "leave_days": 2,
    "late_arrivals": 3,
    "half_days": 0,
    "total_work_hours": 163.5,
    "average_daily_hours": 8.6,
    "overtime_hours": 3.5,
    "attendance_percentage": 90.48,
    "lop_days": 0,
    "comp_offs_earned": 0
  }
}
```

---

## 5. Leave

Manages the full leave lifecycle — application, approval/rejection, cancellation, and balance tracking — for all leave types defined in the NovaTech Leave Policy (HR-POL-003).

### Leave Request Schema

```json
{
  "id": "LV-2025-08821",
  "employee_id": "EMP-00123",
  "leave_type": "EL",
  "leave_type_label": "Earned Leave",
  "from_date": "2025-07-14",
  "to_date": "2025-07-18",
  "duration_days": 5,
  "half_day": false,
  "reason": "Annual family vacation to Coorg",
  "status": "pending",
  "applied_on": "2025-06-29T10:30:00Z",
  "approver": {
    "id": "EMP-00045",
    "name": "Arjun Mehta"
  },
  "approved_on": null,
  "rejection_reason": null,
  "attachments": [],
  "comments": []
}
```

---

### 5.1 List Leave Requests

Returns paginated leave requests with filtering support.

```
GET /leave
```

**Authentication required:** Yes · **Roles:** `employee` (own only), `hr_manager`, `admin` (all), `manager` (team only)

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `employee_id` | string | Token identity | Filter by employee (HR/manager only) |
| `status` | string | — | `pending`, `approved`, `rejected`, `cancelled` |
| `leave_type` | string | — | `CL`, `SL`, `EL`, `ML`, `PatL`, `BL`, `CO`, `LOP` |
| `from_date` | date | — | Leave start on or after |
| `to_date` | date | — | Leave start on or before |
| `page` | integer | `1` | Page number |
| `limit` | integer | `20` | Records per page (max `50`) |

#### Response `200 OK`

```json
{
  "status": "success",
  "data": [
    {
      "id": "LV-2025-08821",
      "leave_type": "EL",
      "leave_type_label": "Earned Leave",
      "from_date": "2025-07-14",
      "to_date": "2025-07-18",
      "duration_days": 5,
      "status": "pending",
      "applied_on": "2025-06-29T10:30:00Z",
      "approver": {
        "id": "EMP-00045",
        "name": "Arjun Mehta"
      }
    },
    {
      "id": "LV-2025-07654",
      "leave_type": "CL",
      "leave_type_label": "Casual Leave",
      "from_date": "2025-06-20",
      "to_date": "2025-06-20",
      "duration_days": 1,
      "status": "approved",
      "applied_on": "2025-06-19T08:10:00Z",
      "approver": {
        "id": "EMP-00045",
        "name": "Arjun Mehta"
      }
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total_records": 12,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false,
    "next_url": null,
    "prev_url": null
  }
}
```

---

### 5.2 Apply for Leave

Submits a new leave request. Validates balance availability, notice period, blackout dates, and clubbing restrictions.

```
POST /leave
```

**Authentication required:** Yes · **Roles:** All (employees apply for themselves; HR can apply on behalf)

#### Request Body

```json
{
  "employee_id": "EMP-00123",
  "leave_type": "EL",
  "from_date": "2025-07-14",
  "to_date": "2025-07-18",
  "half_day": false,
  "half_day_session": null,
  "reason": "Annual family vacation to Coorg",
  "attachments": [],
  "notify_team": true
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `employee_id` | string | ✅ | Omit to default to token identity |
| `leave_type` | string | ✅ | Valid leave type code |
| `from_date` | date | ✅ | Leave start date |
| `to_date` | date | ✅ | Leave end date; must be ≥ `from_date` |
| `half_day` | boolean | ✅ | `true` for half-day leave (CL or EL only) |
| `half_day_session` | string | Conditional | `"morning"` or `"afternoon"` (required if `half_day` is `true`) |
| `reason` | string | ✅ | Min 10 characters |
| `attachments` | array | ❌ | Array of base64-encoded documents (required for SL > 3 days) |
| `notify_team` | boolean | ❌ | Send Slack/email notification to team (default `true`) |

#### Response `201 Created`

```json
{
  "status": "success",
  "message": "Leave request LV-2025-08821 submitted successfully. Awaiting manager approval.",
  "data": {
    "id": "LV-2025-08821",
    "employee_id": "EMP-00123",
    "leave_type": "EL",
    "leave_type_label": "Earned Leave",
    "from_date": "2025-07-14",
    "to_date": "2025-07-18",
    "duration_days": 5,
    "half_day": false,
    "reason": "Annual family vacation to Coorg",
    "status": "pending",
    "applied_on": "2025-06-29T10:30:00Z",
    "approver": {
      "id": "EMP-00045",
      "name": "Arjun Mehta"
    },
    "balance_after_approval": {
      "EL": 8
    }
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Insufficient leave balance | `422 Unprocessable Entity` | `INSUFFICIENT_BALANCE` |
| Minimum notice period not met | `422 Unprocessable Entity` | `NOTICE_PERIOD_NOT_MET` |
| Blackout date conflict | `422 Unprocessable Entity` | `BLACKOUT_DATE_CONFLICT` |
| Overlapping leave request exists | `409 Conflict` | `OVERLAPPING_LEAVE` |
| Clubbing restriction violated | `422 Unprocessable Entity` | `CLUBBING_RESTRICTION` |
| Medical certificate missing (SL > 3 days) | `422 Unprocessable Entity` | `ATTACHMENT_REQUIRED` |

---

### 5.3 Get Leave Request

Returns full details for a single leave request.

```
GET /leave/{leave_id}
```

**Authentication required:** Yes · **Roles:** Owner, reporting manager, `hr_manager`, `admin`

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "id": "LV-2025-08821",
    "employee_id": "EMP-00123",
    "employee_name": "Priya Sharma",
    "leave_type": "EL",
    "leave_type_label": "Earned Leave",
    "from_date": "2025-07-14",
    "to_date": "2025-07-18",
    "duration_days": 5,
    "half_day": false,
    "reason": "Annual family vacation to Coorg",
    "status": "pending",
    "applied_on": "2025-06-29T10:30:00Z",
    "approver": {
      "id": "EMP-00045",
      "name": "Arjun Mehta",
      "designation": "Engineering Manager"
    },
    "approved_on": null,
    "rejection_reason": null,
    "attachments": [],
    "comments": [
      {
        "author": "EMP-00123",
        "author_name": "Priya Sharma",
        "comment": "Pre-booked travel; please consider.",
        "created_at": "2025-06-29T10:32:00Z"
      }
    ],
    "audit_trail": [
      {
        "action": "applied",
        "by": "EMP-00123",
        "at": "2025-06-29T10:30:00Z"
      }
    ]
  }
}
```

---

### 5.4 Approve / Reject Leave

Manager or HR action on a pending leave request.

```
PATCH /leave/{leave_id}/decision
```

**Authentication required:** Yes · **Roles:** Reporting manager, `hr_manager`, `admin`

#### Request Body

```json
{
  "action": "approve",
  "comment": "Approved. Enjoy your vacation!"
}
```

```json
{
  "action": "reject",
  "comment": "We are in a critical sprint during this period. Please reschedule."
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `action` | string | ✅ | `approve` or `reject` |
| `comment` | string | ✅ (reject) | Required for rejection; optional for approval |

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Leave request LV-2025-08821 has been approved.",
  "data": {
    "id": "LV-2025-08821",
    "status": "approved",
    "approved_on": "2025-06-29T14:15:00Z",
    "approved_by": {
      "id": "EMP-00045",
      "name": "Arjun Mehta"
    },
    "updated_balances": {
      "EL": {
        "before": 13,
        "deducted": 5,
        "after": 8
      }
    }
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Leave already actioned | `409 Conflict` | `LEAVE_ALREADY_ACTIONED` |
| Caller is not the assigned approver | `403 Forbidden` | `NOT_ASSIGNED_APPROVER` |

---

### 5.5 Cancel Leave Request

Employee cancels a pending or approved leave request.

```
PATCH /leave/{leave_id}/cancel
```

**Authentication required:** Yes · **Roles:** Owner, `hr_manager`, `admin`

#### Request Body

```json
{
  "reason": "Travel plans changed due to a family emergency."
}
```

#### Response `200 OK`

```json
{
  "status": "success",
  "message": "Leave request LV-2025-08821 has been cancelled. EL balance restored.",
  "data": {
    "id": "LV-2025-08821",
    "status": "cancelled",
    "cancelled_at": "2025-07-01T09:00:00Z",
    "restored_balance": {
      "EL": {
        "before": 8,
        "restored": 5,
        "after": 13
      }
    }
  }
}
```

#### Error Responses

| Scenario | Status | `error_code` |
|---|---|---|
| Leave already started or completed | `409 Conflict` | `LEAVE_IN_PROGRESS` |
| Less than 1 working day notice for cancellation | `422 Unprocessable Entity` | `CANCELLATION_NOTICE_REQUIRED` |

---

### 5.6 Get Leave Balances

Returns current leave balances for an employee across all leave types.

```
GET /leave/balances/{employee_id}
```

**Authentication required:** Yes · **Roles:** `employee` (own only), `hr_manager`, `admin`

#### Query Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `as_of_date` | date | Today | Calculate projected balance as of a future date |

#### Response `200 OK`

```json
{
  "status": "success",
  "data": {
    "employee_id": "EMP-00123",
    "as_of_date": "2025-06-29",
    "leave_year": "2025 (Jan–Dec)",
    "balances": [
      {
        "leave_type": "EL",
        "label": "Earned Leave",
        "entitled": 18,
        "accrued_to_date": 9,
        "used": 4,
        "pending_approval": 5,
        "available": 0,
        "carry_forward": 0,
        "encashable": 0,
        "lapse_date": null
      },
      {
        "leave_type": "CL",
        "label": "Casual Leave",
        "entitled": 8,
        "accrued_to_date": 8,
        "used": 1,
        "pending_approval": 0,
        "available": 7,
        "carry_forward": 0,
        "encashable": 0,
        "lapse_date": "2025-12-31"
      },
      {
        "leave_type": "SL",
        "label": "Sick Leave",
        "entitled": 10,
        "accrued_to_date": 10,
        "used": 0,
        "pending_approval": 0,
        "available": 10,
        "carry_forward": 0,
        "encashable": 0,
        "lapse_date": "2025-12-31"
      },
      {
        "leave_type": "CO",
        "label": "Compensatory Off",
        "entitled": 0,
        "accrued_to_date": 2,
        "used": 1,
        "pending_approval": 0,
        "available": 1,
        "carry_forward": 0,
        "encashable": 0,
        "lapse_date": "2025-08-14"
      }
    ],
    "summary": {
      "total_leave_days_taken_ytd": 5,
      "total_lop_days_ytd": 0
    }
  }
}
```

---

## 6. Pagination & Filtering

### Pagination

All list endpoints use **cursor-less offset pagination** with the following standard parameters and response envelope.

#### Request Parameters

| Parameter | Type | Default | Notes |
|---|---|---|---|
| `page` | integer | `1` | 1-indexed page number |
| `limit` | integer | Varies | Max limit varies by endpoint |

#### Response Envelope

```json
{
  "status": "success",
  "data": [...],
  "pagination": {
    "page": 2,
    "limit": 20,
    "total_records": 87,
    "total_pages": 5,
    "has_next": true,
    "has_prev": true,
    "next_url": "/employees?page=3&limit=20",
    "prev_url": "/employees?page=1&limit=20"
  }
}
```

### Filtering

Use query parameters directly on list endpoints. Multiple filters are combined with **AND** logic. Example:

```
GET /employees?department=Engineering&status=active&level=IC3&location=Bengaluru
```

### Sorting

```
GET /employees?sort=date_of_joining&order=asc
```

Supported sort directions: `asc`, `desc`. If `order` is omitted, the default is `desc`.

### Field Selection (Sparse Fieldsets)

Request only the fields you need to reduce response size:

```
GET /employees?fields=id,first_name,last_name,email,designation
```

---

## 7. Error Responses

All error responses share a consistent structure.

### Error Response Schema

```json
{
  "status": "error",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more fields failed validation.",
    "details": [
      {
        "field": "email",
        "issue": "Email address is already registered to another employee."
      },
      {
        "field": "date_of_birth",
        "issue": "Employee must be at least 18 years old at the time of joining."
      }
    ],
    "request_id": "req_01j3ab7xyz",
    "timestamp": "2025-06-29T10:30:00Z",
    "docs_url": "https://docs.ems.novatech.in/errors/VALIDATION_ERROR"
  }
}
```

### Common Error Codes

| `error_code` | HTTP Status | Description |
|---|---|---|
| `VALIDATION_ERROR` | `400` | One or more request body fields failed validation |
| `INVALID_TOKEN` | `401` | JWT is malformed or has an invalid signature |
| `TOKEN_EXPIRED` | `401` | Access token has expired; use refresh token |
| `TOKEN_INVALID` | `401` | Refresh token is invalid or has been rotated |
| `INVALID_CREDENTIALS` | `401` | Email or password is incorrect |
| `ACCOUNT_LOCKED` | `403` | Account locked after 5 failed login attempts |
| `FORBIDDEN` | `403` | Authenticated user lacks permission for this action |
| `NOT_ASSIGNED_APPROVER` | `403` | Caller is not the designated approver |
| `EMPLOYEE_NOT_FOUND` | `404` | No employee found with the given ID |
| `LEAVE_NOT_FOUND` | `404` | No leave request found with the given ID |
| `ATTENDANCE_NOT_FOUND` | `404` | No attendance record found |
| `METHOD_NOT_ALLOWED` | `405` | HTTP method not supported on this endpoint |
| `CONFLICT` | `409` | Request conflicts with current state |
| `ALREADY_CLOCKED_IN` | `409` | Employee has an active clock-in for today |
| `NOT_CLOCKED_IN` | `409` | No active clock-in session to clock out from |
| `OVERLAPPING_LEAVE` | `409` | A leave request already exists for overlapping dates |
| `EMAIL_ALREADY_EXISTS` | `409` | Email address is already registered |
| `ALREADY_TERMINATED` | `409` | Employee is already in terminated status |
| `LEAVE_ALREADY_ACTIONED` | `409` | Leave has already been approved or rejected |
| `LEAVE_IN_PROGRESS` | `409` | Leave cannot be cancelled after it has started |
| `INSUFFICIENT_BALANCE` | `422` | Not enough leave balance for requested days |
| `NOTICE_PERIOD_NOT_MET` | `422` | Minimum advance notice requirement not satisfied |
| `BLACKOUT_DATE_CONFLICT` | `422` | Requested dates fall within a declared blackout period |
| `CLUBBING_RESTRICTION` | `422` | Combination of leave types violates clubbing rules |
| `ATTACHMENT_REQUIRED` | `422` | Medical certificate or other document must be attached |
| `OUTSIDE_GEOFENCE` | `403` | Clock-in rejected; device location is outside the allowed office perimeter |
| `RATE_LIMIT_EXCEEDED` | `429` | Too many requests; see `Retry-After` header |
| `INTERNAL_SERVER_ERROR` | `500` | Unexpected server error; contact support with `request_id` |
| `SERVICE_UNAVAILABLE` | `503` | API is temporarily unavailable for maintenance |

---

## 8. HTTP Status Code Reference

| Code | Name | When Used |
|---|---|---|
| `200 OK` | Success | Successful GET, PUT, PATCH, DELETE with body |
| `201 Created` | Created | Successful POST that creates a resource |
| `204 No Content` | No Content | Successful operation with no response body (logout) |
| `400 Bad Request` | Bad Request | Malformed JSON, missing required fields |
| `401 Unauthorized` | Unauthorized | Missing, invalid, or expired authentication token |
| `403 Forbidden` | Forbidden | Authenticated but lacks permission |
| `404 Not Found` | Not Found | Resource does not exist |
| `405 Method Not Allowed` | Method Not Allowed | HTTP verb not supported on this endpoint |
| `409 Conflict` | Conflict | Request conflicts with current resource state |
| `422 Unprocessable Entity` | Unprocessable | Syntactically valid but semantically invalid (business rule violation) |
| `429 Too Many Requests` | Rate Limited | Request rate exceeded; observe `Retry-After` |
| `500 Internal Server Error` | Server Error | Unexpected failure; include `request_id` when reporting |
| `503 Service Unavailable` | Unavailable | Planned maintenance or circuit breaker open |

---

## 9. Rate Limiting

Rate limits are applied per authenticated user (by JWT `sub` claim) and per IP for unauthenticated endpoints.

| Endpoint Group | Limit |
|---|---|
| `POST /auth/login` | 10 requests / minute |
| `POST /auth/refresh` | 20 requests / minute |
| Read endpoints (GET) | 300 requests / minute |
| Write endpoints (POST, PUT, PATCH, DELETE) | 60 requests / minute |

### Rate Limit Headers

Every response includes the following headers:

```
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 247
X-RateLimit-Reset: 1719657660
Retry-After: 42            # Only present on 429 responses
```

### Rate Limit Exceeded Response `429`

```json
{
  "status": "error",
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. You have exceeded the rate limit of 300 requests/minute.",
    "retry_after_seconds": 42,
    "request_id": "req_01j3ab7xyz",
    "timestamp": "2025-06-29T10:30:00Z"
  }
}
```

---

## 10. Changelog

| Version | Date | Author | Changes |
|---|---|---|---|
| `2.0.0` | 2025-01-01 | API Platform Team | JWT RS256; refresh token rotation; sparse fieldsets; standardised error envelope |
| `1.5.0` | 2024-07-01 | API Platform Team | Added Comp-Off and LOP leave types; geo-fence on clock-in |
| `1.4.0` | 2024-01-15 | API Platform Team | Attendance summary endpoint; pagination `next_url` / `prev_url` |
| `1.3.0` | 2023-09-01 | API Platform Team | Paternity leave; LGBTQ+ non-birthing partner support |
| `1.0.0` | 2023-06-01 | API Platform Team | Initial release |

---

> **Support:** For API issues, contact `api-support@novatech.in` or raise a ticket at `helpdesk.novatech.in`.
> Include the `request_id` from the error response to expedite diagnosis.
>
> **Postman Collection:** Available at `https://docs.ems.novatech.in/postman` — includes pre-configured environments for dev, staging, and production.
