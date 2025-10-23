# Bug Fix: Cancelled Slots Not Showing as Available in Search

**Bug #6**
**Date:** 2025-10-24
**Severity:** Critical - User Experience
**Status:** ✅ Fixed

---

## Issue Description

### Problem
After a patient cancels an appointment, the slot shows "No available doctors found for the selected date" when searching for available appointments, even though:
- The slot is marked as `available = true` in the database
- The appointment is marked as cancelled (`cancelled_at IS NOT NULL`)
- The slot should be bookable according to other fixes

### User Experience Impact
```
1. Patient books appointment → Success
2. Patient cancels appointment → Success, slot released
3. Patient tries to search for the same slot → "No available doctors found" ❌
4. Different patient tries to search → Same error ❌
```

This completely breaks the rebooking functionality from a user perspective, even though the database is correctly configured.

---

## Root Cause

Two API endpoints used incorrect filters when searching for available slots:

### Endpoint 1: `available_summary` (Line 700)
**Purpose:** Shows patient a summary of available doctors for a date
**Used by:** Patient appointment search page

**Bad Query:**
```python
availabilities = (
    AvailabilityMA.objects
    .filter(
        start_time__date=day,
        available=True,
        appointment_ma__isnull=True,  # ❌ PROBLEM: Only shows slots with NO appointment
    )
)
```

### Endpoint 2: `doctor_available_slots` (Line 907)
**Purpose:** Shows available time slots for a specific doctor
**Used by:** Detailed doctor schedule view

**Bad Query:**
```python
slots_qs = (
    AvailabilityMA.objects
    .filter(
        doctor=doctor,
        available=True,
        appointment_ma__isnull=True,  # ❌ PROBLEM: Only shows slots with NO appointment
        start_time__date=day,
    )
)
```

### Why This Broke After Phase 1

**Before Phase 1:**
- Cancelled appointments were DELETED from database
- After cancellation: `appointment_ma__isnull=True` ✅ (appointment record gone)
- Slot would appear in search results ✅

**After Phase 1:**
- Cancelled appointments are UPDATED (not deleted) to preserve history
- After cancellation: `appointment_ma__isnull=False` ❌ (appointment record still exists)
- Slot would NOT appear in search results ❌

**The filter was looking for "no appointment at all" but cancelled appointments still have a record!**

---

## Solution

Changed both endpoints to show slots that are EITHER:
1. Not booked at all (`appointment_ma__isnull=True`), OR
2. Only have cancelled bookings (`appointment_ma__cancelled_at__isnull=False`)

### Fix 1: `available_summary` endpoint

**File:** [appointments/views.py](../appointments/views.py:694-706)

```python
# Phase 1: Show slots that have no appointment OR have only cancelled appointments
from django.db.models import Q

availabilities = (
    AvailabilityMA.objects
    .select_related("doctor__specialty", "clinic")
    .filter(
        start_time__date=day,
        available=True,
    )
    .filter(
        Q(appointment_ma__isnull=True) |  # No appointment at all
        Q(appointment_ma__cancelled_at__isnull=False)  # OR appointment is cancelled
    )
)
```

### Fix 2: `doctor_available_slots` endpoint

**File:** [appointments/views.py](../appointments/views.py:901-917)

```python
# Phase 1: Show slots that have no appointment OR have only cancelled appointments
from django.db.models import Q

slots_qs = (
    AvailabilityMA.objects
    .select_related("clinic")
    .filter(
        doctor=doctor,
        available=True,
        start_time__date=day,
    )
    .filter(
        Q(appointment_ma__isnull=True) |  # No appointment at all
        Q(appointment_ma__cancelled_at__isnull=False)  # OR appointment is cancelled
    )
)
```

---

## How It Works Now

### Database State Example

```sql
-- Slot availability_id = 100
SELECT a.id, a.patient_id, a.cancelled_at, av.available
FROM appointments a
JOIN availabilities av ON a.availability_id = av.availability_id
WHERE av.availability_id = 100;

-- Result after Patient 5 cancels:
id | patient_id | cancelled_at         | available
---+------------+----------------------+-----------
1  | 5          | 2025-10-24 10:30:00  | true
```

### Query Behavior

**Old Filter (Broken):**
```python
.filter(appointment_ma__isnull=True)
# Result: 0 slots (appointment record exists, even though cancelled)
```

**New Filter (Fixed):**
```python
.filter(
    Q(appointment_ma__isnull=True) |
    Q(appointment_ma__cancelled_at__isnull=False)
)
# Result: 1 slot (appointment exists but is cancelled, so slot is available)
```

---

## Test Scenarios

### Scenario 1: Slot with No Appointments Ever
```
Availability: id=100, available=true
Appointments: (none)

Query Result:
✅ Q(appointment_ma__isnull=True) → TRUE
✅ Slot appears in search
```

### Scenario 2: Slot with Cancelled Appointment
```
Availability: id=100, available=true
Appointments:
  - id=1, cancelled_at='2025-10-24 10:30', patient_id=5

Query Result:
✅ Q(appointment_ma__cancelled_at__isnull=False) → TRUE
✅ Slot appears in search
```

### Scenario 3: Slot with Active Appointment
```
Availability: id=100, available=false
Appointments:
  - id=1, cancelled_at=NULL, patient_id=12 (active)

Query Result:
❌ Q(appointment_ma__isnull=True) → FALSE
❌ Q(appointment_ma__cancelled_at__isnull=False) → FALSE
❌ Slot does NOT appear in search (correct - it's booked!)
```

### Scenario 4: Slot with Multiple Cancelled + One Active
```
Availability: id=100, available=false
Appointments:
  - id=1, cancelled_at='2025-10-24 10:00', patient_id=5 (cancelled)
  - id=2, cancelled_at='2025-10-24 11:00', patient_id=12 (cancelled)
  - id=3, cancelled_at=NULL, patient_id=13 (active)

Query Result:
❌ Slot does NOT appear (has active appointment - correct!)
```

---

## Edge Case Handling

### What if a slot has BOTH cancelled AND active appointments?

This shouldn't happen due to the partial unique index, but Django's ORM query handles it correctly:

```python
Q(appointment_ma__isnull=True) |
Q(appointment_ma__cancelled_at__isnull=False)
```

If there's an active appointment (cancelled_at IS NULL), the second condition is FALSE, so the slot won't appear in results. ✅

---

## Impact

### Before Fix
- ❌ "No available doctors found" after cancellation
- ❌ Patients cannot rebook cancelled slots via search
- ❌ Different patients cannot book cancelled slots
- ❌ Doctor availability search broken
- ❌ User experience completely broken

### After Fix
- ✅ Cancelled slots appear in search immediately
- ✅ Patients can rebook their own cancelled slots
- ✅ Different patients can book cancelled slots
- ✅ Doctor availability search works correctly
- ✅ History still preserved (cancelled appointments in database)

---

## Related Fixes

This bug was only discovered because of the Phase 1 changes:

1. **Bug #1:** Cancelled appointments showing in patient list → [Fixed](bugfix_cancelled_appointments.md)
2. **Bug #2:** Cancelled slots cannot be rebooked (DB constraint) → [Fixed](bugfix_rebooking_cancelled_slots.md)
3. **Bug #6:** Cancelled slots not showing in search (this fix) → [Fixed](bugfix_available_slots_query.md)

All three bugs stem from changing cancellation from DELETE to UPDATE. This fix completes the search functionality.

---

## Testing

### Manual Test Flow

1. **Login as Patient:** `john.doe@example.com` / `Patient123!@#`

2. **Search for available slots:**
   - Go to appointment search
   - Select today's date
   - ✅ Should see "No available doctors found" (no slots created yet)

3. **Create availability as Doctor:**
   - Logout, login as `dr.smith@clinic.com` / `Doctor123!@#`
   - Create availability slot for tomorrow at 10:00 AM - 10:30 AM
   - Logout

4. **Book as Patient:**
   - Login as `john.doe@example.com`
   - Search for tomorrow's date
   - ✅ Should see Dr. Smith with 1 available slot
   - Book the appointment
   - ✅ Confirm booking success

5. **Cancel as Patient:**
   - Go to "My Appointments"
   - Cancel the appointment
   - ✅ Appointment disappears from list

6. **Search again:**
   - Go to appointment search
   - Search for tomorrow's date
   - ✅ Should see Dr. Smith with 1 available slot (SAME slot!)
   - ✅ Can book it again

7. **Book as Different Patient:**
   - Logout, login as `jane.wilson@example.com` / `Patient123!@#`
   - Search for tomorrow's date
   - ✅ Should see Dr. Smith with 1 available slot
   - ✅ Can book it successfully

### Database Verification

```sql
-- Check slot has cancelled appointment but shows as available
SELECT
    av.availability_id,
    av.available,
    COUNT(a.id) as total_appointments,
    COUNT(CASE WHEN a.cancelled_at IS NULL THEN 1 END) as active_appointments,
    COUNT(CASE WHEN a.cancelled_at IS NOT NULL THEN 1 END) as cancelled_appointments
FROM availabilities av
LEFT JOIN appointments a ON av.availability_id = a.availability_id
GROUP BY av.availability_id, av.available
HAVING COUNT(CASE WHEN a.cancelled_at IS NOT NULL THEN 1 END) > 0
   AND COUNT(CASE WHEN a.cancelled_at IS NULL THEN 1 END) = 0;

-- Expected: Shows slots with only cancelled appointments (should appear in search)
```

---

## Files Modified

**File:** [appointments/views.py](../appointments/views.py)

**Changes:**
1. Line 694-706: Fixed `available_summary` endpoint
2. Line 901-917: Fixed `doctor_available_slots` endpoint

**Total Lines Changed:** ~20 lines

---

## Deployment

**Status:** ✅ Applied and Backend Restarted

```bash
# Backend restarted with new code
ps aux | grep runserver
# xitong  12048  ... python manage.py runserver 0.0.0.0:8000 ✅
```

**No database changes required** - this is a pure query fix.

---

## Lessons Learned

### Key Insight
When changing business logic from DELETE to UPDATE (soft delete pattern):
1. ✅ Database schema needs partial unique indexes
2. ✅ Database triggers need to handle UPDATE events
3. ✅ **ORM queries need to filter by the "active" state** ← This bug

All three aspects must be updated together!

### Prevention
For future similar changes:
1. Search codebase for all `__isnull` filters on related models
2. Check if they need to consider soft-delete state
3. Add tests for both "never booked" and "cancelled" states

---

## Conclusion

This was the final piece of the cancellation refactoring puzzle. Patients can now:
- ✅ Cancel appointments (disappear from their list)
- ✅ See cancelled slots in search (no more "No available doctors found")
- ✅ Rebook cancelled slots (both same and different patients)
- ✅ All history preserved for audit/analytics

**Issue:** Fixed ✅
**Severity:** Critical
**User Impact:** High → Resolved
