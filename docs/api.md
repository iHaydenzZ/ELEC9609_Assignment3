# Dental Appointment System – API Contract 

## 0. Conventions
- Base URL: `/api`
- Content-Type: `application/json; charset=UTF-8`
- Timezone: `Australia/Sydney`；建议 ISO8601
- Pagination: `page=1`, `page_size=10`；响应包含 `meta:{page,page_size,total}`
- Unified Response:
  - Success: `{ "ok": true, "data": {...}, "meta": {...} }`
  - Error: `{ "ok": false, "error": { "code": "...", "message": "..." } }`

## 1. Error Codes
`NOT_IMPLEMENTED, NOT_FOUND, VALIDATION_ERROR, AUTH_REQUIRED, FORBIDDEN, APPT_SLOT_TAKEN, POLICY_WINDOW_BLOCKED, CONFLICT`

## 2. Health
- GET `/api/ping` → `{"ok":true,"data":{"service":"dental","version":"0.1"}}`

## 3. Auth (Stub)
- POST `/api/auth/register` (501)
- POST `/api/auth/login` (501)

## 4. Dentists
- GET `/api/dentists?kw=&specialty=&clinic=&suburb=&page=&page_size=` → 空数组 + `meta`
- GET `/api/dentists/{id}` → 结构：`{id,name,clinic,avg_rating,languages,specialties,bio}`
- GET `/api/dentists/{id}/slots?date=YYYY-MM-DD` → 结构：`["09:00","09:30",...]`

## 5. Appointments
- POST `/api/appointments` (501)
- GET `/api/appointments/my?status=&date=&kw=&page=&page_size=` → 空数组 + `meta`

## 6. Model Hints
- accounts.User(AbstractUser, role)
- accounts.Doctor(OneToOne→User)
- clinics.{Clinic, Specialty, Dentist(OneToOne→Doctor, FK Clinic, M2M Specialty), Availability, ExceptionDay}
- appointments.{Appointment(UNIQUE(dentist,start_at)), Message, Rating, AuditLog}

## 7. Security Notes
- 简单≥2：密码复杂度、激活邮件、失败重试限流、会话超时
- 高级≥1：推荐 Email OTP(MFA)
