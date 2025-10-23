# Bug Fix: Cancelled Appointments Still Showing in Upcoming Appointments

## Issue Description

**Problem:** When a patient cancels an appointment, they receive a success notification, but the cancelled appointment still appears in their "Upcoming Appointments" list.

**Root Cause:** In Phase 1, we changed the cancellation logic from DELETE to UPDATE to preserve appointment history for audit purposes. The appointment now has `cancelled_at`, `cancelled_by_id`, and `cancellation_reason` fields set when cancelled. However, the `list_my_appointments` API endpoint was not filtering out cancelled appointments.

---

## Solution

### Files Modified: [appointments/views.py](../appointments/views.py)

### Changes Made:

#### 1. **Patient Appointment List** (Line 381)
Added filter to exclude cancelled appointments:

```python
qs = (
    AppointmentMA.objects.select_related(...)
    .filter(patient=patient)
    .filter(cancelled_at__isnull=True)  # ✅ NEW: Exclude cancelled appointments
    .order_by("availability__start_time")
)
```

**Effect:** Patients will no longer see cancelled appointments in their upcoming/past appointment lists.

---

#### 2. **Doctor Schedule View** (Line 596)
Updated appointment lookup to exclude cancelled appointments:

```python
appointment = AppointmentMA.objects.select_related("patient", "specialty").get(
    availability_id=availability.availability_id,
    cancelled_at__isnull=True  # ✅ NEW: Only show active appointments
)
```

**Effect:** Doctors will see cancelled slots as "available" again, allowing them to be rebooked.

---

#### 3. **Admin Appointment Serialization** (Lines 81-84)
Added cancellation fields to appointment responses:

```python
# Phase 1: Cancellation tracking
"cancelledAt": appointment.cancelled_at.isoformat() if ... else None,
"cancelledById": getattr(appointment, "cancelled_by_id", None),
"cancellationReason": getattr(appointment, "cancellation_reason", None),
"updatedAt": appointment.updated_at.isoformat() if ... else None,
```

**Effect:** Admin users can see which appointments are cancelled and track cancellation history.

---

## How Cancellation Works Now

### Patient Cancels Appointment:

1. **Request:** `POST /api/appointments/{id}/cancel/`
2. **Database Update:**
   ```sql
   UPDATE appointments SET
       cancelled_at = now(),
       cancelled_by_id = {patient_id},
       cancellation_reason = 'Patient cancelled',
       updated_at = now()
   WHERE id = {appointment_id}
   ```
3. **Availability Update:** Slot is marked as `available = true` again
4. **Response:** Returns `{"id": ..., "message": "Appointment cancelled", "cancelled_at": "..."}`

### Patient Views Appointments:

1. **Request:** `GET /api/appointments/my/`
2. **Query Filter:** `WHERE cancelled_at IS NULL` (only active appointments)
3. **Response:** Returns only upcoming/past appointments that haven't been cancelled

### Doctor Views Schedule:

1. **Request:** `GET /api/appointments/schedule/?date=2025-10-24`
2. **Query Filter:** For each availability slot, check if there's an appointment with `cancelled_at IS NULL`
3. **Response:** Cancelled slots show as `"isBooked": false, "isAvailable": true`

### Admin Views All Appointments:

1. **Request:** `GET /api/admin/appointments/`
2. **Query Filter:** Shows ALL appointments (including cancelled)
3. **Response:** Each appointment includes cancellation fields:
   - `cancelledAt`: When it was cancelled
   - `cancelledById`: Which patient cancelled it
   - `cancellationReason`: Why it was cancelled
   - `updatedAt`: Last update timestamp

---

## Testing

### Test Case 1: Patient Cancels and Views List

1. Login as patient: `john.doe@example.com` / `Patient123!@#`
2. Book an appointment
3. Cancel the appointment
4. View "My Appointments" page
5. ✅ **Expected:** Cancelled appointment should NOT appear in the list

### Test Case 2: Doctor Views Schedule After Cancellation

1. Login as doctor: `dr.smith@clinic.com` / `Doctor123!@#`
2. View schedule for a date where patient cancelled an appointment
3. ✅ **Expected:** The slot should show as "Available" and can be booked again

### Test Case 3: Admin Tracks Cancellations

1. Login as admin: `admin@clinic.com` / `Admin123!@#`
2. View all appointments
3. ✅ **Expected:** Can see cancelled appointments with cancellation details (when, who, why)

---

## Database State

### Before Cancellation:
```sql
SELECT id, patient_id, status, cancelled_at FROM appointments WHERE id = 123;
```
| id  | patient_id | status  | cancelled_at |
|-----|------------|---------|--------------|
| 123 | 5          | Waiting | NULL         |

### After Cancellation:
```sql
SELECT id, patient_id, status, cancelled_at, cancelled_by_id, cancellation_reason
FROM appointments WHERE id = 123;
```
| id  | patient_id | status  | cancelled_at         | cancelled_by_id | cancellation_reason |
|-----|------------|---------|----------------------|-----------------|---------------------|
| 123 | 5          | Waiting | 2025-10-23 22:30:15 | 5               | Patient cancelled   |

**Note:** The appointment record is preserved for audit trail but excluded from active lists.

---

## API Changes

### No Breaking Changes

All existing endpoints continue to work. The changes are additive:

- ✅ Patient list excludes cancelled appointments (expected behavior)
- ✅ Doctor schedule excludes cancelled appointments (expected behavior)
- ✅ Admin responses now include cancellation fields (additional data)

### Frontend Compatibility

The frontend doesn't need immediate changes:
- Cancelled appointments automatically disappear from patient views
- Doctor schedules automatically show cancelled slots as available
- Admin views will receive extra fields but can ignore them if not implemented

---

## Benefits

1. **User Experience:** Patients no longer see cancelled appointments cluttering their list
2. **Doctor Experience:** Cancelled slots become available for rebooking automatically
3. **Audit Trail:** System retains full cancellation history for reporting and compliance
4. **Data Integrity:** No data loss when cancellations occur
5. **Flexibility:** Admin can view cancellation patterns and reasons

---

## Future Enhancements (Optional)

1. Add "Cancelled Appointments" tab for patients to view their cancellation history
2. Add cancellation statistics to admin dashboard
3. Add "rebook" functionality for cancelled appointments
4. Track cancellation fees or penalties if business rules require it
5. Send email notifications to both patient and doctor when appointments are cancelled

---

## Deployment Notes

**No database migration required!**

The cancellation fields were already added in Phase 1. This fix only updates the query filters in the views.

Just restart the backend server:
```bash
# Kill old process
lsof -ti:8000 | xargs kill -9

# Start new process
source .venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

---

**Issue:** Fixed ✅
**Version:** Phase 1
**Date:** 2025-10-23
