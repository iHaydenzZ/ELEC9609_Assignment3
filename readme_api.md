# Dental Appointment Scheduling API

This reference lists every REST-style endpoint exposed by the Django backend. All responses follow the unified envelope defined in `docs/api.md`:

- Success: `{ "ok": true, "data": { ... }, "meta": { ... } }`
- Error: `{ "ok": false, "error": { "code": "...", "message": "..." } }`

**Base URL:** `http://127.0.0.1:8000/api` (frontend relies on the same origin via proxy)  
**Auth:** Session-based; obtain `csrftoken` from `GET /api/ping` and send cookies + `X-CSRFToken` for mutating calls. Roles: `ADMIN`, `DOCTOR`, `PATIENT`.

See `docs/api.md` for additional conventions, pagination rules, and exhaustive field definitions.

---

## Error Codes

`AUTH_REQUIRED, FORBIDDEN, VALIDATION_ERROR, NOT_FOUND, CONFLICT, NOT_IMPLEMENTED, APPT_SLOT_TAKEN, POLICY_WINDOW_BLOCKED`

---

## 1. Health & Session Priming

### GET /api/ping
- **Auth:** none (also issues CSRF cookie)
- **Description:** Lightweight readiness probe.

**Request**
```http
GET /api/ping HTTP/1.1
Host: localhost:8000
```

**Response**
```json
{
  "ok": true,
  "data": { "service": "dental", "version": "0.1" }
}
```

---

## 2. Authentication

### POST /api/auth/register
- **Auth:** none
- **Description:** Creates a new user (default role PATIENT).

```http
POST /api/auth/register HTTP/1.1
Content-Type: application/json

{
  "name": "Alice Lee",
  "email": "alice@example.com",
  "password": "StrongPass123!",
  "role": "PATIENT"
}
```

```json
{
  "ok": true,
  "data": {
    "id": 42,
    "username": "alice@example.com",
    "email": "alice@example.com",
    "role": "PATIENT"
  }
}
```

### POST /api/auth/login
- **Auth:** none
- **Description:** Establishes a Django session; may require MFA.

```json
{
  "email": "alice@example.com",
  "password": "StrongPass123!"
}
```

Successful login:
```json
{
  "ok": true,
  "data": {
    "id": 42,
    "username": "alice@example.com",
    "email": "alice@example.com",
    "role": "PATIENT"
  }
}
```

MFA pending:
```json
{
  "ok": true,
  "data": {
    "mfaRequired": true,
    "redirect": "/accounts/mfa/verify/"
  }
}
```

### POST /api/auth/logout
- **Auth:** session

```json
{
  "ok": true,
  "data": { "message": "Logged out" }
}
```

### GET /api/auth/me
- **Auth:** session

```json
{
  "ok": true,
  "data": {
    "id": 42,
    "username": "alice@example.com",
    "email": "alice@example.com",
    "role": "PATIENT"
  }
}
```

---

## 3. Doctor Self-Service

### GET /api/doctors/me
### PATCH /api/doctors/me
- **Auth:** DOCTOR
- **Description:** Read or partially update profile (`name`, `phone`, `specialtyId`).

```http
PATCH /api/doctors/me
Content-Type: application/json

{ "phone": "+61-400-555-111", "specialtyId": 3 }
```

```json
{
  "ok": true,
  "data": {
    "id": 7,
    "name": "Dr. Maya Singh",
    "email": "dr.singh@clinic.com",
    "gender": "FEMALE",
    "specialtyId": 3,
    "phone": "+61-400-555-111"
  }
}
```

### POST /api/availability
- **Auth:** DOCTOR
- **Description:** Creates a slot in the legacy `medical_appointment.availabilities` table.

```json
{
  "date": "2025-05-02",
  "start": "09:00",
  "end": "09:30",
  "clinic_id": 2
}
```

```json
{
  "ok": true,
  "data": {
    "id": 118,
    "date": "2025-05-02",
    "start": "09:00",
    "end": "09:30",
    "clinic_id": 2,
    "message": "Availability slot created successfully"
  }
}
```

### GET /api/appointments/doctor-schedule
- **Auth:** DOCTOR (or ADMIN with `doctor_id` query)
- **Query:** `date=YYYY-MM-DD` (defaults to today)

```http
GET /api/appointments/doctor-schedule?date=2025-05-02 HTTP/1.1
Cookie: sessionid=...
```

```json
{
  "ok": true,
  "data": [
    {
      "id": 118,
      "datetime": "2025-05-02T09:00:00+10:00",
      "duration": 30,
      "isBooked": true,
      "isAvailable": false,
      "isExpired": false,
      "clinic": "Sydney CBD Dental",
      "clinicAddress": "123 George St",
      "doctor": { "id": 7, "name": "Dr. Maya Singh", "email": "dr.singh@clinic.com" },
      "status": "waiting",
      "appointmentType": "Orthodontics",
      "patient": {
        "id": 24,
        "name": "John Doe",
        "phone": "+61-400-888-999",
        "email": "john.doe@example.com"
      }
    }
  ],
  "meta": { "date": "2025-05-02", "count": 1 }
}
```

### GET /api/appointments/doctor-available-slots
- **Auth:** session optional (public patient search)
- **Query:** `doctor_id`, `date`, optional `clinic`
- **Description:** Lists only free/cancelled slots plus doctor specialties.

```http
GET /api/appointments/doctor-available-slots?doctor_id=7&date=2025-05-02 HTTP/1.1
```

```json
{
  "ok": true,
  "data": [
    {
      "id": 119,
      "doctorId": 7,
      "doctorName": "Dr. Maya Singh",
      "clinic": "Sydney CBD Dental",
      "clinicId": 2,
      "address": "123 George St",
      "datetime": "2025-05-02T11:00:00+10:00",
      "displayDate": "2025-05-02",
      "duration": 30,
      "specialties": [
        { "id": 3, "name": "Orthodontics", "fee": 120.0 }
      ]
    }
  ],
  "meta": { "date": "2025-05-02", "count": 1 }
}
```

---

## 4. Patient Booking Experience

### GET /api/appointments/available-summary
- **Auth:** optional
- **Query:** `date` (required), optional `specialty`, `clinic`, `doctor_name`
- **Description:** Aggregated per-doctor slot counts for a day.

```http
GET /api/appointments/available-summary?date=2025-05-02&specialty=Orthodontics HTTP/1.1
```

```json
{
  "ok": true,
  "data": [
    {
      "doctorId": 7,
      "doctorName": "Dr. Maya Singh",
      "doctorEmail": "dr.singh@clinic.com",
      "specialty": "Orthodontics",
      "specialtyId": 3,
      "clinic": "Sydney CBD Dental",
      "clinicId": 2,
      "address": "123 George St",
      "remainingCount": 3,
      "nextSlot": "2025-05-02T09:00:00+10:00",
      "specialties": [
        { "id": 3, "name": "Orthodontics", "fee": 120.0 }
      ],
      "requestedDate": "2025-05-02"
    }
  ],
  "meta": {
    "date": "2025-05-02",
    "count": 1,
    "specialties": [{ "id": 3, "name": "Orthodontics", "fee": 120.0 }],
    "clinics": [{ "id": 2, "name": "Sydney CBD Dental", "address": "123 George St" }]
  }
}
```

### POST /api/appointments
- **Auth:** PATIENT
- **Description:** Books a free slot.

```json
{ "availability_id": 119 }
```

```json
{
  "ok": true,
  "data": {
    "id": 501,
    "availability_id": 119,
    "status": "waiting",
    "fee": 120.0,
    "currency": "AUD",
    "billing_status": "pending",
    "message": "Appointment booked successfully"
  }
}
```

### GET /api/appointments/my
- **Auth:** PATIENT
- **Query:** `page`, `page_size`, `include_past`

```http
GET /api/appointments/my?page=1&page_size=5 HTTP/1.1
Cookie: sessionid=...
```

```json
{
  "ok": true,
  "data": [
    {
      "id": 501,
      "status": "waiting",
      "billing_status": "pending",
      "fee": 120.0,
      "currency": "AUD",
      "created_at": "2025-04-20T01:22:11+10:00",
      "start_time": "2025-05-02T11:00:00+10:00",
      "end_time": "2025-05-02T11:30:00+10:00",
      "doctor_id": 7,
      "doctor_name": "Dr. Maya Singh",
      "doctor_email": "dr.singh@clinic.com",
      "clinic_id": 2,
      "clinic": "Sydney CBD Dental",
      "clinic_address": "123 George St",
      "specialty_id": 3,
      "specialty_name": "Orthodontics"
    }
  ],
  "meta": { "page": 1, "page_size": 5, "count": 1, "upcoming_only": true }
}
```

### POST /api/appointments/{id}/cancel
- **Auth:** PATIENT
- **Description:** Cancels an upcoming appointment respecting `RESCHEDULE_WINDOW_HOURS` (2h lock).

```http
POST /api/appointments/501/cancel HTTP/1.1
Cookie: sessionid=...
```

```json
{
  "ok": true,
  "data": {
    "id": 501,
    "status": "cancelled",
    "cancelledAt": "2025-04-25T08:10:00+10:00",
    "message": "Appointment cancelled and slot released"
  }
}
```

### GET /api/clinics
- **Auth:** none

```json
{
  "ok": true,
  "data": [
    {
      "id": 2,
      "name": "Sydney CBD Dental",
      "address": "123 George St, Sydney",
      "phone": "+61-2-9999-1111",
      "opening_hours": "Mon-Fri 08:00-18:00"
    }
  ],
  "meta": { "count": 3 }
}
```

---

## 5. Admin Endpoints

All admin APIs require an authenticated user with `role=ADMIN`.

### GET /api/admin/doctors

```json
{
  "ok": true,
  "data": [
    {
      "id": 7,
      "name": "Dr. Maya Singh",
      "email": "dr.singh@clinic.com",
      "phone": "+61-400-555-111",
      "gender": "FEMALE",
      "role": "Doctor",
      "specialty": {
        "id": 3,
        "name": "Orthodontics",
        "description": "Braces & Invisalign",
        "fee": 120.0
      }
    }
  ],
  "meta": { "count": 3 }
}
```

### GET /api/admin/doctors/{id}
### PATCH /api/admin/doctors/{id}
### PUT /api/admin/doctors/{id}

```http
PATCH /api/admin/doctors/7
Content-Type: application/json

{ "phone": "+61-400-777-000", "gender": "FEMALE" }
```

```json
{
  "ok": true,
  "data": {
    "id": 7,
    "name": "Dr. Maya Singh",
    "email": "dr.singh@clinic.com",
    "phone": "+61-400-777-000",
    "gender": "FEMALE",
    "role": "Doctor",
    "specialty": { "id": 3, "name": "Orthodontics", "fee": 120.0 }
  }
}
```

### GET /api/admin/patients

```json
{
  "ok": true,
  "data": [
    {
      "id": 24,
      "name": "John Doe",
      "email": "john.doe@example.com",
      "phone": "+61-400-888-999",
      "gender": "MALE",
      "dateOfBirth": "1994-01-10",
      "role": "Patient"
    }
  ],
  "meta": { "count": 5 }
}
```

### GET /api/admin/users

```json
{
  "ok": true,
  "data": [
    {
      "id": 1,
      "email": "admin@clinic.com",
      "role": "ADMIN",
      "is_staff": true,
      "is_active": true,
      "username": "admin@clinic.com"
    }
  ],
  "meta": { "count": 9 }
}
```

### GET /api/admin/users/{id}
### PATCH /api/admin/users/{id}

```http
PATCH /api/admin/users/24
Content-Type: application/json

{ "role": "DOCTOR", "is_staff": true }
```

```json
{
  "ok": true,
  "data": {
    "id": 24,
    "email": "john.doe@example.com",
    "role": "DOCTOR",
    "is_staff": true,
    "is_active": true,
    "username": "john.doe@example.com"
  }
}
```

### GET /api/admin/appointments
- **Query:** `status`, `billing_status`, `doctor_id`, `patient`, `start_date`, `end_date`, `limit` (default 50, max 200)

```http
GET /api/admin/appointments?status=waiting&limit=20 HTTP/1.1
Cookie: sessionid=...
```

```json
{
  "ok": true,
  "data": [
    {
      "id": 501,
      "status": "waiting",
      "billingStatus": "pending",
      "fee": 120.0,
      "currency": "AUD",
      "paidAt": null,
      "createdAt": "2025-04-20T01:22:11+10:00",
      "startTime": "2025-05-02T11:00:00+10:00",
      "endTime": "2025-05-02T11:30:00+10:00",
      "patient": { "id": 24, "name": "John Doe", "email": "john.doe@example.com" },
      "doctor": { "id": 7, "name": "Dr. Maya Singh", "email": "dr.singh@clinic.com" },
      "clinic": { "id": 2, "name": "Sydney CBD Dental", "address": "123 George St" },
      "specialty": { "id": 3, "name": "Orthodontics", "fee": 120.0 }
    }
  ],
  "meta": { "count": 1, "limit": 20 }
}
```

### GET /api/admin/appointments/{id}
### PATCH /api/admin/appointments/{id}

```http
PATCH /api/admin/appointments/501
Content-Type: application/json

{ "status": "confirmed", "billingStatus": "paid" }
```

```json
{
  "ok": true,
  "data": {
    "id": 501,
    "status": "confirmed",
    "billingStatus": "Paid",
    "fee": 120.0,
    "currency": "AUD",
    "paidAt": "2025-04-25T09:30:00+10:00",
    "patient": { "id": 24, "name": "John Doe" },
    "doctor": { "id": 7, "name": "Dr. Maya Singh" },
    "clinic": { "id": 2, "name": "Sydney CBD Dental" }
  }
}
```

---

## 6. Additional Resources

- **docs/api.md** – canonical API contract, status/versioning information, and notes on planned endpoints (`NOT_IMPLEMENTED` responses).
- **readme_backend.md** – backend startup instructions, database bootstrap, and environment configuration.

When adding new routes, update this file along with `docs/api.md` to keep the contract in sync with implementation and frontend expectations.
