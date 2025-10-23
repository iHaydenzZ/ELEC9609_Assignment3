# Bug Fix: Cancelled Appointment Slots Cannot Be Rebooked

## Issue Description

**Problem:** After a patient cancels an appointment, the availability slot cannot be booked again by another patient (or even the same patient). The system shows the slot as "available" but booking attempts fail.

**Root Cause:**

In Phase 1, we changed the cancellation logic from DELETE to UPDATE to preserve appointment history. However, the `appointments` table had a UNIQUE constraint on `availability_id`:

```sql
UNIQUE (availability_id)  -- Old constraint
```

This constraint prevents ANY appointment (even cancelled ones) from sharing the same `availability_id`. So when we UPDATE an appointment with `cancelled_at` instead of DELETING it, the appointment record still exists in the database, blocking new bookings for that slot.

---

## Solution

Replace the UNIQUE constraint with a **partial unique index** that only enforces uniqueness for ACTIVE (non-cancelled) appointments:

```sql
-- New partial unique index
CREATE UNIQUE INDEX idx_appointments_availability_active
    ON appointments(availability_id) WHERE cancelled_at IS NULL;
```

This allows:
- ✅ Only ONE active appointment per availability slot
- ✅ Multiple cancelled appointments for the same slot (history preserved)
- ✅ Rebooking cancelled slots

---

## Technical Details

### Before Fix:

```sql
-- Table constraint
UNIQUE (availability_id)

-- Result:
-- ❌ appointment_1: availability_id=123, cancelled_at=NULL     (active)
-- ❌ appointment_2: availability_id=123, cancelled_at=NULL     (FAILS - duplicate!)
-- ❌ appointment_3: availability_id=123, cancelled_at='...'    (FAILS - duplicate!)
```

**Problem:** Even cancelled appointments block the constraint.

### After Fix:

```sql
-- Partial unique index
CREATE UNIQUE INDEX idx_appointments_availability_active
    ON appointments(availability_id) WHERE cancelled_at IS NULL;

-- Result:
-- ✅ appointment_1: availability_id=123, cancelled_at=NULL     (active - OK)
-- ✅ appointment_2: availability_id=123, cancelled_at='2025-10-23 10:00' (cancelled - OK)
-- ✅ appointment_3: availability_id=123, cancelled_at='2025-10-23 11:00' (cancelled - OK)
-- ✅ appointment_4: availability_id=123, cancelled_at=NULL     (new booking - OK)
-- ❌ appointment_5: availability_id=123, cancelled_at=NULL     (FAILS - already has active booking)
```

**Solution:** Only active appointments (where `cancelled_at IS NULL`) are checked for uniqueness.

---

## Files Modified

### 1. [docs/db/init.sql](../docs/db/init.sql)

**Line 113:** Removed `UNIQUE (availability_id)` constraint from table definition

**Lines 130-132:** Added partial unique index:
```sql
CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_availability_active
    ON appointments(availability_id) WHERE cancelled_at IS NULL;
```

### 2. Database Migration Applied

```sql
-- Drop old constraint
ALTER TABLE appointments DROP CONSTRAINT IF EXISTS appointments_availability_id_key;

-- Create new partial unique index
CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_availability_active
    ON appointments(availability_id) WHERE cancelled_at IS NULL;
```

---

## How It Works Now

### Scenario: Patient Cancels and Another Patient Books

1. **Initial State:**
   - Availability slot: `availability_id = 100`, `available = false`
   - Appointment: `id = 1`, `availability_id = 100`, `patient_id = 5`, `cancelled_at = NULL`

2. **Patient 5 Cancels:**
   ```sql
   UPDATE appointments
   SET cancelled_at = now(),
       cancelled_by_id = 5,
       cancellation_reason = 'Patient cancelled'
   WHERE id = 1;

   UPDATE availabilities SET available = true WHERE availability_id = 100;
   ```

   **Result:**
   - Availability slot: `availability_id = 100`, `available = true` ✅
   - Appointment: `id = 1`, `availability_id = 100`, `cancelled_at = '2025-10-23 10:30'` ✅

3. **Patient 12 Books Same Slot:**
   ```sql
   INSERT INTO appointments (patient_id, availability_id, ...)
   VALUES (12, 100, ...);
   ```

   **Result:**
   - Appointment: `id = 2`, `availability_id = 100`, `patient_id = 12`, `cancelled_at = NULL` ✅
   - Old appointment still exists: `id = 1`, `availability_id = 100`, `cancelled_at = '...'` ✅
   - Partial unique index allows this because old appointment has `cancelled_at IS NOT NULL`

4. **If Patient 13 Tries to Book (While Patient 12's Appointment Active):**
   ```sql
   INSERT INTO appointments (patient_id, availability_id, ...)
   VALUES (13, 100, ...);
   ```

   **Result:**
   - ❌ **ERROR:** duplicate key value violates unique constraint "idx_appointments_availability_active"
   - This is correct - slot is already booked by Patient 12!

---

## Testing

### Manual Test:

1. **Setup:**
   ```bash
   # Login as Patient
   # Email: john.doe@example.com
   # Password: Patient123!@#
   ```

2. **Book an appointment:**
   - Find an available slot
   - Book it
   - Verify it appears in "My Appointments"

3. **Cancel the appointment:**
   - Click "Cancel" on the appointment
   - Verify success notification

4. **Try to book the same slot again:**
   - Go back to appointment search
   - Find the same slot (should show as "Available")
   - ✅ **Expected:** Booking succeeds!

5. **Verify different patient can book:**
   - Logout
   - Login as different patient: `jane.wilson@example.com` / `Patient123!@#`
   - Find and book the same slot
   - ✅ **Expected:** Booking succeeds!

### Database Verification:

```sql
-- Check appointments for a specific availability
SELECT id, patient_id, cancelled_at, created_at
FROM appointments
WHERE availability_id = 100
ORDER BY created_at;

-- Expected result (example):
-- id | patient_id | cancelled_at         | created_at
-- ---+------------+----------------------+---------------------
-- 1  | 5          | 2025-10-23 10:30:00  | 2025-10-23 10:00:00
-- 2  | 12         | NULL                 | 2025-10-23 11:00:00
-- 3  | 12         | 2025-10-23 11:30:00  | 2025-10-23 11:00:00  (if Patient 12 cancelled)
-- 4  | 13         | NULL                 | 2025-10-23 12:00:00  (if Patient 13 booked after)
```

---

## Benefits

1. ✅ **Slots are reusable:** Cancelled slots can be booked again immediately
2. ✅ **History preserved:** All cancelled appointments remain in database for audit
3. ✅ **Data integrity:** Still prevents double-booking (only one active appointment per slot)
4. ✅ **Flexibility:** Patients can cancel and rebook without restrictions
5. ✅ **Analytics:** Can track cancellation patterns and rebooking rates

---

## Edge Cases Handled

### 1. Same Patient Cancels and Rebooks
```sql
-- Patient 5 books slot 100
INSERT INTO appointments (patient_id, availability_id, ...) VALUES (5, 100, ...);

-- Patient 5 cancels
UPDATE appointments SET cancelled_at = now() WHERE id = 1;

-- Patient 5 books same slot again
INSERT INTO appointments (patient_id, availability_id, ...) VALUES (5, 100, ...);
-- ✅ Works! Creates new appointment record
```

### 2. Multiple Cancellations on Same Slot
```sql
-- History of slot 100:
-- Patient 5 booked, then cancelled
-- Patient 12 booked, then cancelled
-- Patient 13 booked, then cancelled
-- Patient 5 booked again (currently active)

-- All 4 appointment records exist in database
-- Partial unique index only checks the active one (Patient 5's current booking)
```

### 3. Doctor Views Schedule
```sql
-- Doctor sees slot 100 with current active booking (Patient 5)
-- Cancelled bookings (12, 13) don't show as "isBooked"
-- This is handled by the filter: cancelled_at IS NULL in views.py
```

---

## Deployment Notes

**Already Applied!** ✅

The database migration has been run on your local database:

```bash
# Verification
psql -h localhost -p 5432 -U postgres -d clinic_management \
  -c "\d medical_appointment.appointments"

# Should show:
# "idx_appointments_availability_active" UNIQUE, btree (availability_id)
#   WHERE cancelled_at IS NULL
```

---

## Database Schema Diff

**Before:**
```sql
CREATE TABLE appointments (
    ...
    UNIQUE (availability_id)  -- ❌ Blocks all duplicates
);
```

**After:**
```sql
CREATE TABLE appointments (
    ...
    -- No constraint here
);

CREATE UNIQUE INDEX idx_appointments_availability_active
    ON appointments(availability_id) WHERE cancelled_at IS NULL;
-- ✅ Only blocks active duplicates
```

---

## Future Enhancements

1. **Cancellation Statistics:**
   ```sql
   -- How many times was slot 100 booked and cancelled?
   SELECT COUNT(*) FROM appointments
   WHERE availability_id = 100 AND cancelled_at IS NOT NULL;
   ```

2. **Popular Slots:**
   ```sql
   -- Which slots get cancelled most often?
   SELECT availability_id, COUNT(*) as cancellation_count
   FROM appointments
   WHERE cancelled_at IS NOT NULL
   GROUP BY availability_id
   ORDER BY cancellation_count DESC;
   ```

3. **Rebooking Rate:**
   ```sql
   -- Slots that were rebooked after cancellation
   SELECT availability_id, COUNT(DISTINCT patient_id) as unique_patients
   FROM appointments
   GROUP BY availability_id
   HAVING COUNT(*) > 1;
   ```

---

**Issue:** Fixed ✅
**Version:** Phase 1
**Date:** 2025-10-24
**Impact:** Critical - Enables core rebooking functionality
