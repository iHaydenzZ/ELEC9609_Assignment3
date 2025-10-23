# Sample Data Schema (Phase 1)

This document describes the structure of `sample_data.json` which is used by the `populate_sample_data` management command.

## Structure Overview

```json
{
  "clinics": [...],
  "specialties": [...],
  "admin": {...},
  "doctors": [...],
  "patients": [...]
}
```

## Clinics

Array of clinic objects with basic information:

```json
{
  "name": "string (unique)",
  "address": "string",
  "phone": "string",
  "opening_hours": "string"
}
```

**Note:** Clinics are created first and have no direct doctor assignment. The doctor-clinic relationship is Many-to-Many via the `doctor_clinics` junction table.

---

## Specialties

Array of specialty objects:

```json
{
  "name": "string (unique)",
  "description": "string"
}
```

Fees are assigned automatically in the populate script:
- General Dentistry: $150
- Orthodontics: $300
- Pediatric Dentistry: $180
- Cosmetic Dentistry: $400
- Oral Surgery: $500

---

## Admin

Single admin user object:

```json
{
  "email": "string (unique)",
  "password": "string (plaintext - will be hashed)",
  "name": "string",
  "role": "Admin"
}
```

**Important:** Admin users are stored in `accounts_user` table with `role='Admin'` and `is_staff=true`, `is_superuser=true`. The `medical_appointment.admin` table was removed in Phase 1.

---

## Doctors

Array of doctor objects with profile, specialties, and clinics:

```json
{
  "email": "string (unique)",
  "password": "string (plaintext - will be hashed)",
  "name": "string",
  "role": "Doctor",
  "profile": {
    "license_no": "string",
    "title": "string (e.g., 'Dr.')",
    "years_experience": integer,
    "phone": "string",
    "gender": "string ('Male' or 'Female')"
  },
  "specialties": ["string array of specialty names"],
  "clinics": ["string array of clinic names"]
}
```

### Creates:
1. **accounts_user** record (username=email, role='Doctor')
2. **accounts_doctorprofile** record (license_no, title, years_experience)
3. **medical_appointment.doctor** record (synced via email)
4. **medical_appointment.doctor_specialties** records (M:M with specialties)
5. **medical_appointment.doctor_clinics** records (M:M with clinics - **Phase 1**)

**Phase 1 Feature:** The first clinic in the `clinics` array is marked as the primary clinic (`is_primary=true`).

---

## Patients

Array of patient objects with profile:

```json
{
  "email": "string (unique)",
  "password": "string (plaintext - will be hashed)",
  "name": "string",
  "role": "Patient",
  "profile": {
    "dob": "string (YYYY-MM-DD format)",
    "gender": "string ('Male' or 'Female')",
    "phone": "string",
    "insurance_id": "string"
  }
}
```

### Creates:
1. **accounts_user** record (username=email, role='Patient')
2. **accounts_patientprofile** record (full_name, dob, phone, insurance_id)
3. **medical_appointment.patient** record (synced via email)

---

## Relationships

### Many-to-Many Relationships (Phase 1):

#### Doctor ↔ Clinics
- Junction table: `medical_appointment.doctor_clinics`
- Fields: `doctor_id`, `clinic_id`, `is_primary`, `created_at`
- Example: Dr. Sarah Smith works at Downtown Dental (primary) and Westside Dental

#### Doctor ↔ Specialties
- Junction table: `medical_appointment.doctor_specialties`
- Fields: `doctor_id`, `specialty_id`
- Example: Dr. Sarah Smith specializes in General Dentistry and Cosmetic Dentistry

---

## Phase 1 Changes

### Removed:
- ❌ `bio` field from doctor profiles (DoctorProfile model doesn't have this field)

### Added:
- ✅ `phone` and `gender` to doctor profiles
- ✅ `clinics` array for each doctor (creates doctor_clinics M:M relationships)
- ✅ `is_primary` flag on doctor_clinics (first clinic in array is primary)

### Modified:
- ✅ Admin users no longer create `medical_appointment.admin` records (table removed)
- ✅ Clinics no longer have `doctor_id` foreign key

---

## Usage

```bash
# Populate database with sample data
python manage.py populate_sample_data
```

This will create:
- 3 clinics
- 5 specialties
- 1 admin user (12 total users with default admins from migrations)
- 3 doctors with profiles, 6 doctor-clinic relationships, 5 specialty relationships
- 5 patients with profiles

---

## Default Passwords

All sample users use role-based passwords:
- Admin: `Admin123!@#`
- Doctors: `Doctor123!@#`
- Patients: `Patient123!@#`

**Warning:** Change these passwords in production!
