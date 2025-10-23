# appointments/views.py
import json
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.views.decorators.http import require_http_methods, require_GET
from django.utils.dateparse import parse_date, parse_datetime
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.utils import OperationalError, ProgrammingError
from common.responses import ok, err
from common.http import get_int, paginate_qs
from common.policies import RESCHEDULE_WINDOW_HOURS
from common.exceptions import (
    DomainError,
    E_AUTH_REQUIRED,
    E_FORBIDDEN,
    E_NOT_IMPLEMENTED,
    E_VALIDATION,
    E_NOT_FOUND,
)
from accounts.models import DoctorMA, DoctorSpecialtyMA, PatientMA
from clinics.models import ClinicMA, SpecialtyMA
from .models import AppointmentMA, AvailabilityMA

User = get_user_model()

_APPOINTMENT_STATUS_LOOKUP = {
    value.lower(): value
    for value, _ in AppointmentMA._meta.get_field("status").choices
}

def _local_iso(dt):
    """Return timezone-local ISO string with offset information."""
    if not dt:
        return None
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return timezone.localtime(dt).isoformat()

def _json_body(request):
    try:
        if not request.body:
            return {}
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        raise DomainError(E_VALIDATION, "Invalid JSON", status=400)

def _ensure_admin(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    if getattr(user, "role", None) != User.Roles.ADMIN:
        raise DomainError(E_FORBIDDEN, "Admin access required", status=403)
    return user

def _serialize_appointment(appointment: AppointmentMA) -> dict:
    availability = getattr(appointment, "availability", None)
    clinic = getattr(availability, "clinic", None)
    doctor = getattr(availability, "doctor", None)
    patient = getattr(appointment, "patient", None)
    specialty = getattr(appointment, "specialty", None)

    def _lower(value):
        return value.lower() if isinstance(value, str) else value

    start_time = getattr(availability, "start_time", None)
    end_time = getattr(availability, "end_time", None)

    return {
        "id": appointment.id,
        "status": _lower(getattr(appointment, "status", None)),
        "billingStatus": _lower(getattr(appointment, "billing_status", None)),
        "fee": float(appointment.fee) if getattr(appointment, "fee", None) is not None else None,
        "currency": getattr(appointment, "currency", None),
        "paidAt": appointment.paid_at.isoformat() if getattr(appointment, "paid_at", None) else None,
        "createdAt": appointment.created_at.isoformat() if getattr(appointment, "created_at", None) else None,
        "startTime": start_time.isoformat() if start_time else None,
        "endTime": end_time.isoformat() if end_time else None,
        # Phase 1: Cancellation tracking
        "cancelledAt": appointment.cancelled_at.isoformat() if getattr(appointment, "cancelled_at", None) else None,
        "cancelledById": getattr(appointment, "cancelled_by_id", None),
        "cancellationReason": getattr(appointment, "cancellation_reason", None),
        "updatedAt": appointment.updated_at.isoformat() if getattr(appointment, "updated_at", None) else None,
        "patient": {
            "id": getattr(patient, "id", None),
            "name": getattr(patient, "name", None),
            "email": getattr(patient, "email", None),
            "phone": getattr(patient, "phone", None),
        },
        "doctor": {
            "id": getattr(doctor, "id", None),
            "name": getattr(doctor, "name", None),
            "email": getattr(doctor, "email", None),
            "gender": getattr(doctor, "gender", None),
            "specialtyId": getattr(doctor, "specialty_id", None),
        },
        "clinic": {
            "id": getattr(clinic, "clinic_id", None),
            "name": getattr(clinic, "name", None),
            "address": getattr(clinic, "address", None),
            "phone": getattr(clinic, "phone", None),
        },
        "specialty": {
            "id": getattr(specialty, "id", None),
            "name": getattr(specialty, "name", None),
            "fee": getattr(specialty, "fee", None),
        },
    }

@require_http_methods(["POST"])
def create_availability(request):
    """
    Create availability slots for a doctor.
    Expects: date, start, end (time strings), and clinic_id
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)

    if getattr(user, "role", None) != User.Roles.DOCTOR:
        raise DomainError(E_FORBIDDEN, "Doctor access required", status=403)

    payload = _json_body(request)
    if not isinstance(payload, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    date_str = payload.get("date")
    start_time_str = payload.get("start")
    end_time_str = payload.get("end")
    clinic_id_param = payload.get("clinic_id") or payload.get("clinicId")

    if not date_str or not start_time_str or not end_time_str:
        raise DomainError(E_VALIDATION, "date, start, and end are required", status=400)

    if not clinic_id_param:
        raise DomainError(E_VALIDATION, "clinic_id is required", status=400)

    # Parse date
    date_obj = parse_date(date_str)
    if date_obj is None:
        raise DomainError(E_VALIDATION, "date must be in YYYY-MM-DD format", status=400)

    # Parse times and create datetime objects
    try:
        from datetime import datetime, time
        start_time_parts = start_time_str.split(":")
        end_time_parts = end_time_str.split(":")

        start_time = time(int(start_time_parts[0]), int(start_time_parts[1]))
        end_time = time(int(end_time_parts[0]), int(end_time_parts[1]))

        start_datetime = timezone.make_aware(
            datetime.combine(date_obj, start_time),
            timezone.get_current_timezone()
        )
        end_datetime = timezone.make_aware(
            datetime.combine(date_obj, end_time),
            timezone.get_current_timezone()
        )
    except (ValueError, IndexError):
        raise DomainError(E_VALIDATION, "start and end must be in HH:MM format", status=400)

    if start_datetime >= end_datetime:
        raise DomainError(E_VALIDATION, "end time must be after start time", status=400)

    # Get clinic
    try:
        clinic = ClinicMA.objects.get(clinic_id=int(clinic_id_param))
    except ClinicMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Clinic not found", status=404)

    with transaction.atomic():
        # Use raw SQL to insert into the unmanaged table
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Get doctor_id
            cursor.execute("""
                SELECT id FROM doctor WHERE email = %s LIMIT 1
            """, [user.email])

            result = cursor.fetchone()
            if not result:
                raise DomainError(E_NOT_FOUND, "Doctor record not found in medical_appointment schema", status=404)

            doctor_id = result[0]

            # Phase 1: Check if doctor is assigned to this clinic
            cursor.execute("""
                SELECT id FROM doctor_clinics
                WHERE doctor_id = %s AND clinic_id = %s
                LIMIT 1
            """, [doctor_id, clinic.clinic_id])

            if not cursor.fetchone():
                raise DomainError(
                    E_FORBIDDEN,
                    "You are not assigned to this clinic. Please contact admin to add you to this clinic first.",
                    status=403
                )

            # Phase 1: Check for conflicts with existing availability slots
            # Doctor cannot be in multiple places at once, so check ALL clinics
            # Overlap condition: existing overlaps with new if:
            # existing_start < new_end AND existing_end > new_start
            cursor.execute("""
                SELECT availability_id, start_time, end_time, clinic_id
                FROM availabilities
                WHERE doctor_id = %s
                  AND start_time < %s
                  AND end_time > %s
                LIMIT 1
            """, [
                doctor_id,
                end_datetime,      # new end
                start_datetime,    # new start
            ])

            conflict = cursor.fetchone()
            if conflict:
                conflict_start = conflict[1]
                conflict_end = conflict[2]
                conflict_clinic_id = conflict[3]

                # Get clinic name for better error message
                cursor.execute("SELECT name FROM clinics WHERE clinic_id = %s", [conflict_clinic_id])
                conflict_clinic_row = cursor.fetchone()
                conflict_clinic_name = conflict_clinic_row[0] if conflict_clinic_row else f"Clinic #{conflict_clinic_id}"

                if conflict_clinic_id == clinic.clinic_id:
                    error_msg = f"Time slot conflicts with existing slot from {conflict_start.strftime('%H:%M')} to {conflict_end.strftime('%H:%M')} at this clinic"
                else:
                    error_msg = f"Time slot conflicts with existing slot from {conflict_start.strftime('%H:%M')} to {conflict_end.strftime('%H:%M')} at {conflict_clinic_name}. You cannot be in two places at once."

                raise DomainError(E_VALIDATION, error_msg, status=400)

            # Insert availability
            cursor.execute("""
                INSERT INTO availabilities (doctor_id, clinic_id, start_time, end_time, available, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING availability_id
            """, [
                doctor_id,
                clinic.clinic_id,
                start_datetime,
                end_datetime,
                True,
                timezone.now()
            ])

            availability_id = cursor.fetchone()[0]

    return ok(data={
        "id": availability_id,
        "date": date_str,
        "start": start_time_str,
        "end": end_time_str,
        "clinic_id": clinic.clinic_id,
        "message": "Availability slot created successfully"
    })

@require_http_methods(["POST"])
def create_appointment(request):
    """
    Create an appointment for a patient.
    Expects: availability_id (int)
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)

    if getattr(user, "role", None) != User.Roles.PATIENT:
        raise DomainError(E_FORBIDDEN, "Patient access required", status=403)

    payload = _json_body(request)
    if not isinstance(payload, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    availability_id_raw = payload.get("availability_id") or payload.get("availabilityId") or payload.get("availability")
    if not availability_id_raw:
        raise DomainError(E_VALIDATION, "availability_id is required", status=400)

    try:
        availability_id = int(availability_id_raw)
    except (TypeError, ValueError):
        raise DomainError(E_VALIDATION, "availability_id must be an integer", status=400)

    with transaction.atomic():
        # Use raw SQL to check and book the availability
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Get patient_id
            cursor.execute("""
                SELECT id FROM patient WHERE email = %s LIMIT 1
            """, [user.email])
            result = cursor.fetchone()
            if not result:
                raise DomainError(E_NOT_FOUND, "Patient record not found", status=404)
            patient_id = result[0]

            # Check availability exists and is available
            cursor.execute("""
                SELECT availability_id, doctor_id, available, start_time, end_time
                FROM availabilities
                WHERE availability_id = %s
                FOR UPDATE
            """, [availability_id])

            result = cursor.fetchone()
            if not result:
                raise DomainError(E_NOT_FOUND, "Availability slot not found", status=404)

            _, doctor_id, is_available, slot_start, slot_end = result
            if not is_available:
                raise DomainError(E_VALIDATION, "This slot is no longer available", status=400)

            # Phase 1: Check if patient already has a conflicting appointment
            # Conflict condition: existing appointment overlaps with new slot if
            # existing_start < new_end AND existing_end > new_start
            cursor.execute("""
                SELECT a.id, av.start_time, av.end_time
                FROM appointments a
                JOIN availabilities av ON a.availability_id = av.availability_id
                WHERE a.patient_id = %s
                  AND a.cancelled_at IS NULL
                  AND av.start_time < %s
                  AND av.end_time > %s
                LIMIT 1
            """, [patient_id, slot_end, slot_start])

            conflict = cursor.fetchone()
            if conflict:
                conflict_id, conflict_start, conflict_end = conflict
                raise DomainError(
                    E_VALIDATION,
                    f"You already have an appointment from {conflict_start.strftime('%Y-%m-%d %H:%M')} to {conflict_end.strftime('%H:%M')} that conflicts with this time slot",
                    status=400
                )

            # Get doctor's specialty and fee
            cursor.execute("""
                SELECT specialty_id FROM doctor WHERE id = %s LIMIT 1
            """, [doctor_id])
            result = cursor.fetchone()
            specialty_id = result[0] if result else None

            # Get specialty fee
            fee = 0.0
            currency = "AUD"
            if specialty_id:
                cursor.execute("""
                    SELECT fee FROM specialty WHERE id = %s LIMIT 1
                """, [specialty_id])
                result = cursor.fetchone()
                if result:
                    fee = float(result[0])

            # Create appointment
            cursor.execute("""
                INSERT INTO appointments (
                    patient_id, availability_id, specialty_id,
                    status, fee, currency, billing_status, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, [
                patient_id,
                availability_id,
                specialty_id,
                "Waiting",
                fee,
                currency,
                "Pending",
                timezone.now()
            ])

            appointment_id = cursor.fetchone()[0]

            # Mark availability as unavailable
            cursor.execute("""
                UPDATE availabilities
                SET available = false
                WHERE availability_id = %s
            """, [availability_id])

    return ok(data={
        "id": appointment_id,
        "availability_id": availability_id,
        "status": "waiting",
        "fee": fee,
        "currency": currency,
        "billing_status": "pending",
        "message": "Appointment booked successfully"
    })

@require_http_methods(["GET"])
def list_my_appointments(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)

    if getattr(user, "role", None) != User.Roles.PATIENT:
        raise DomainError(E_FORBIDDEN, "Patient access required", status=403)

    try:
        patient = PatientMA.objects.get(email=user.email)
    except PatientMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Patient record not found", status=404)

    page = get_int(request, "page", 1, lo=1)
    page_size = get_int(request, "page_size", 10, lo=1, hi=50)

    include_past_raw = request.GET.get("include_past") or request.GET.get("includePast")
    include_past = str(include_past_raw).lower() in {"1", "true", "yes", "on"}

    qs = (
        AppointmentMA.objects.select_related(
            "availability",
            "availability__clinic",
            "availability__doctor",
            "specialty",
        )
        .filter(patient=patient)
        .filter(cancelled_at__isnull=True)  # Phase 1: Exclude cancelled appointments
        .order_by("availability__start_time")
    )

    now = timezone.now()
    if not include_past:
        qs = qs.filter(Q(availability__start_time__gte=now) | Q(availability__end_time__gte=now))

    qs_page, meta = paginate_qs(qs, page, page_size)

    results = []
    for appointment in qs_page:
        availability = getattr(appointment, "availability", None)
        doctor = getattr(availability, "doctor", None) if availability else None
        clinic = getattr(availability, "clinic", None) if availability else None
        start = getattr(availability, "start_time", None)
        end = getattr(availability, "end_time", None)
        specialty = getattr(appointment, "specialty", None)

        results.append({
            "id": appointment.id,
            "status": (appointment.status or "").lower() or None,
            "billing_status": (appointment.billing_status or "").lower() or None,
            "fee": float(appointment.fee) if appointment.fee is not None else None,
            "currency": appointment.currency,
            "created_at": _local_iso(appointment.created_at),
            "start_time": _local_iso(start),
            "end_time": _local_iso(end),
            "doctor_id": getattr(doctor, "id", None),
            "doctor_name": getattr(doctor, "name", None),
            "doctor_email": getattr(doctor, "email", None),
            "doctor_specialty_id": getattr(doctor, "specialty_id", None),
            "clinic_id": getattr(clinic, "clinic_id", None),
            "clinic": getattr(clinic, "name", None),
            "clinic_address": getattr(clinic, "address", None),
            "clinic_phone": getattr(clinic, "phone", None),
            "specialty_id": getattr(specialty, "id", None),
            "specialty_name": getattr(specialty, "name", None),
        })

    meta.update({"upcoming_only": not include_past})
    return ok(data=results, meta=meta)

@require_http_methods(["POST"])
def cancel_appointment(request, appointment_id: int):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)

    if getattr(user, "role", None) != User.Roles.PATIENT:
        raise DomainError(E_FORBIDDEN, "Patient access required", status=403)

    try:
        patient = PatientMA.objects.get(email=user.email)
    except PatientMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Patient record not found", status=404)

    now = timezone.now()

    with transaction.atomic():
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            cursor.execute(
                """
                SELECT a.availability_id, av.start_time, a.cancelled_at
                FROM appointments a
                JOIN availabilities av ON a.availability_id = av.availability_id
                WHERE a.id = %s AND a.patient_id = %s
                FOR UPDATE
                """,
                [appointment_id, patient.id],
            )
            row = cursor.fetchone()
            if not row:
                raise DomainError(E_NOT_FOUND, "Appointment not found", status=404)

            # Phase 1: Check if already cancelled
            availability_id, start_time, cancelled_at = row
            if cancelled_at is not None:
                raise DomainError(
                    E_VALIDATION,
                    "This appointment has already been cancelled",
                    status=400,
                )

            if start_time is not None:
                start_dt = start_time
                if timezone.is_naive(start_dt):
                    start_dt = timezone.make_aware(start_dt, timezone.get_current_timezone())
                if start_dt <= now + timedelta(hours=RESCHEDULE_WINDOW_HOURS):
                    raise DomainError(
                        E_FORBIDDEN,
                        f"Appointments cannot be cancelled within {RESCHEDULE_WINDOW_HOURS} hours of the start time",
                        status=400,
                    )

            # Phase 1: Update appointment with cancellation tracking instead of deleting
            cursor.execute("""
                UPDATE appointments
                SET cancelled_at = %s,
                    cancelled_by_id = %s,
                    cancellation_reason = %s,
                    updated_at = %s
                WHERE id = %s
            """, [timezone.now(), patient.id, "Patient cancelled", timezone.now(), appointment_id])

            # Mark availability as available again
            cursor.execute(
                "UPDATE availabilities SET available = true WHERE availability_id = %s",
                [availability_id],
            )

    return ok(
        data={
            "id": appointment_id,
            "message": "Appointment cancelled",
            "cancelled_at": timezone.now().isoformat(),
        }
    )

@require_GET
def list_clinics(request):
    """
    Get list of all clinics
    """
    clinics = ClinicMA.objects.all().order_by('clinic_id')
    data = [{
        "id": clinic.clinic_id,
        "name": clinic.name,
        "address": clinic.address,
        "phone": clinic.phone,
        "opening_hours": clinic.opening_hours,
    } for clinic in clinics]

    return ok(data=data, meta={"count": len(data)})

@require_GET
def doctor_schedule(request):
    """
    Return all availability slots for the authenticated doctor on a specific day with booking status.
    Expects optional date (YYYY-MM-DD, defaults to today).
    Can also accept doctor_id for backwards compatibility.
    """
    user = getattr(request, "user", None)

    # Check if doctor_id is provided (for backwards compatibility or admin use)
    doctor_id_raw = request.GET.get("doctor_id") or request.GET.get("doctorId")

    if doctor_id_raw:
        try:
            doctor_id = int(doctor_id_raw)
            doctor = DoctorMA.objects.select_related("specialty").get(pk=doctor_id)
        except (TypeError, ValueError):
            return err(E_VALIDATION, "doctor_id must be an integer", status=400)
        except DoctorMA.DoesNotExist:
            return err(E_NOT_FOUND, "Doctor not found", status=404)
    else:
        # Get doctor from authenticated user
        if not user or not user.is_authenticated:
            return err(E_AUTH_REQUIRED, "Login required", status=401)

        if getattr(user, "role", None) != User.Roles.DOCTOR:
            return err(E_FORBIDDEN, "Doctor access required", status=403)

        # Get doctor from medical_appointment schema using email
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")
            cursor.execute("SELECT id FROM doctor WHERE email = %s LIMIT 1", [user.email])
            result = cursor.fetchone()
            if not result:
                return err(E_NOT_FOUND, "Doctor record not found", status=404)
            doctor_id = result[0]

        try:
            doctor = DoctorMA.objects.select_related("specialty").get(pk=doctor_id)
        except DoctorMA.DoesNotExist:
            return err(E_NOT_FOUND, "Doctor not found", status=404)

    date_str = request.GET.get("date")
    if date_str:
        day = parse_date(date_str)
        if day is None:
            return err(E_VALIDATION, "date must be in YYYY-MM-DD format", status=400)
    else:
        day = timezone.localdate()

    # Create datetime range for the entire day in the server's timezone
    # This ensures we get all slots for the selected date regardless of timezone
    from datetime import datetime, time
    start_of_day = timezone.make_aware(datetime.combine(day, time.min), timezone.get_current_timezone())
    end_of_day = timezone.make_aware(datetime.combine(day, time.max), timezone.get_current_timezone())

    # Get all availability slots for the doctor on this day
    availabilities = (
        AvailabilityMA.objects
        .select_related("clinic")
        .filter(
            doctor_id=doctor.id,
            start_time__gte=start_of_day,
            start_time__lte=end_of_day,
        )
        .order_by("start_time")
    )

    data = []
    for availability in availabilities:
        clinic = availability.clinic
        start_time = availability.start_time
        end_time = availability.end_time

        if start_time and end_time:
            duration_minutes = int((end_time - start_time).total_seconds() // 60)
        else:
            duration_minutes = None

        # Check if this slot is booked (Phase 1: exclude cancelled appointments)
        try:
            appointment = AppointmentMA.objects.select_related("patient", "specialty").get(
                availability_id=availability.availability_id,
                cancelled_at__isnull=True  # Only show active appointments
            )
            is_booked = True
            patient = appointment.patient
            appointment_status = (appointment.status or "waiting").lower()
            specialty = appointment.specialty
        except AppointmentMA.DoesNotExist:
            is_booked = False
            patient = None
            appointment_status = None
            specialty = None

        # Check if slot is expired (start time has passed)
        is_expired = False
        if start_time:
            current_time = timezone.now()
            # Ensure start_time is timezone-aware for comparison
            if timezone.is_naive(start_time):
                start_time_aware = timezone.make_aware(start_time, timezone.get_current_timezone())
            else:
                start_time_aware = start_time
            is_expired = start_time_aware < current_time

        slot_data = {
            "id": availability.availability_id,
            "datetime": start_time.isoformat() if start_time else None,
            "duration": duration_minutes,
            "isBooked": is_booked,
            "isAvailable": availability.available,
            "isExpired": is_expired,
            "clinic": getattr(clinic, "name", None),
            "clinicAddress": getattr(clinic, "address", None),
            "doctor": {
                "id": doctor.id,
                "name": doctor.name,
                "email": doctor.email,
            },
        }

        if is_booked:
            slot_data["status"] = appointment_status
            slot_data["appointmentType"] = getattr(specialty, "name", None) or "Consultation"
            slot_data["patient"] = {
                "id": getattr(patient, "id", None),
                "name": getattr(patient, "name", None),
                "phone": getattr(patient, "phone", None),
                "email": getattr(patient, "email", None),
            }

        data.append(slot_data)

    return ok(data=data, meta={"date": day.isoformat(), "count": len(data)})

# Patient list view summary endpoint
@require_GET
def available_summary(request):
    """
    Return per-doctor summary of remaining bookable slots for a specific day.
    Optional filters: specialty, clinic, doctor_name (case-insensitive).
    """
    date_str = request.GET.get("date")
    if not date_str:
        return err(E_VALIDATION, "date is required", status=400)

    day = parse_date(date_str)
    if day is None:
        return err(E_VALIDATION, "date must be in YYYY-MM-DD format", status=400)

    specialty = request.GET.get("specialty")
    clinic = request.GET.get("clinic")
    doctor_name = request.GET.get("doctor_name") or request.GET.get("doctor")

    # Phase 1: Show slots that have no appointment OR have only cancelled appointments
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

    if clinic:
        if clinic.isdigit():
            availabilities = availabilities.filter(clinic_id=int(clinic))
        else:
            availabilities = availabilities.filter(clinic__name__icontains=clinic)

    if specialty:
        if specialty.isdigit():
            spec_id = int(specialty)
            availabilities = availabilities.filter(
                Q(doctor__specialty_id=spec_id) |
                Q(doctor__doctor_specialty_links__specialty_id=spec_id)
            )
        else:
            availabilities = availabilities.filter(
                Q(doctor__specialty__name__icontains=specialty) |
                Q(doctor__doctor_specialty_links__specialty__name__icontains=specialty)
            )

    if doctor_name:
        availabilities = availabilities.filter(doctor__name__icontains=doctor_name)

    availabilities = availabilities.distinct().order_by("doctor_id", "start_time")

    summary_lookup: dict[int, dict] = {}
    ordered_summary: list[dict] = []
    specialty_meta: dict[tuple, dict] = {}
    clinic_meta: dict[tuple, dict] = {}
    for availability in availabilities:
        doctor = availability.doctor
        clinic_obj = availability.clinic
        if doctor is None:
            continue
        doc_id = doctor.id

        entry = summary_lookup.get(doc_id)
        if entry is None:
            specialty_obj = getattr(doctor, "specialty", None)
            entry = {
                "doctorId": doc_id,
                "doctorName": doctor.name,
                "doctorEmail": doctor.email,
                "specialty": getattr(specialty_obj, "name", None),
                "specialtyId": getattr(specialty_obj, "id", None),
                "clinic": getattr(clinic_obj, "name", None),
                "clinicId": getattr(clinic_obj, "clinic_id", None),
                "address": getattr(clinic_obj, "address", None),
                "remainingCount": 0,
                "_next_slot": availability.start_time,
            }
            summary_lookup[doc_id] = entry
            ordered_summary.append(entry)

        specialty_obj = getattr(doctor, "specialty", None)
        if specialty_obj:
            spec_id = getattr(specialty_obj, "id", None)
            spec_name = getattr(specialty_obj, "name", None)
            if spec_name:
                specialty_meta[(spec_id, spec_name)] = {"id": spec_id, "name": spec_name}

        entry["remainingCount"] += 1
        slot_start = availability.start_time
        prev_best = entry.get("_next_slot")
        if prev_best is None or (slot_start and slot_start < prev_best):
            entry["_next_slot"] = slot_start
            entry["clinic"] = getattr(clinic_obj, "name", None)
            entry["clinicId"] = getattr(clinic_obj, "clinic_id", None)
            entry["address"] = getattr(clinic_obj, "address", None)

        if clinic_obj:
            clinic_id = getattr(clinic_obj, "clinic_id", None)
            clinic_name = getattr(clinic_obj, "name", None)
            if clinic_name:
                clinic_meta[(clinic_id, clinic_name)] = {
                    "id": clinic_id,
                    "name": clinic_name,
                    "address": getattr(clinic_obj, "address", None),
                }

    doctor_ids = [entry.get("doctorId") for entry in ordered_summary if entry.get("doctorId")]
    specialties_by_doctor: dict[int, list[dict]] = {}
    if doctor_ids:
        qs_links = (
            DoctorSpecialtyMA.objects
            .select_related("specialty")
            .filter(doctor_id__in=doctor_ids)
        )
        for link in qs_links:
            spec = link.specialty
            if not spec:
                continue
            specialties_by_doctor.setdefault(link.doctor_id, []).append({
                "id": spec.id,
                "name": spec.name,
                "fee": getattr(spec, "fee", None),
                "description": getattr(spec, "description", None),
            })

    for entry in ordered_summary:
        next_slot = entry.pop("_next_slot", None)
        entry["nextSlot"] = _local_iso(next_slot)

        doc_id = entry.get("doctorId")
        spec_list = list(specialties_by_doctor.get(doc_id, []))

        base_spec = None
        if entry.get("specialty") or entry.get("specialtyId"):
            base_spec = {
                "id": entry.get("specialtyId"),
                "name": entry.get("specialty"),
            }
            if base_spec["name"]:
                already_present = any(
                    (spec.get("id") == base_spec["id"] and base_spec["id"] is not None)
                    or (spec.get("name") == base_spec["name"])
                    for spec in spec_list
                )
                if not already_present:
                    spec_list.append({
                        "id": base_spec.get("id"),
                        "name": base_spec.get("name"),
                        "fee": None,
                        "description": None,
                    })

        spec_list.sort(key=lambda spec: (spec.get("name") or "").lower())
        entry["specialties"] = spec_list
        entry["requestedDate"] = day.isoformat()
        if spec_list:
            primary = spec_list[0]
            entry["specialty"] = primary.get("name")
            entry["specialtyId"] = primary.get("id")

        for spec in spec_list:
            key = (spec.get("id"), spec.get("name"))
            if key not in specialty_meta:
                specialty_meta[key] = {
                    "id": spec.get("id"),
                    "name": spec.get("name"),
                    "fee": spec.get("fee"),
                    "description": spec.get("description"),
                }

    specialties_meta_list = sorted(
        specialty_meta.values(),
        key=lambda item: (item["name"] or "").lower(),
    )
    clinics_meta_list = sorted(
        clinic_meta.values(),
        key=lambda item: (item["name"] or "").lower(),
    )

    return ok(
        data=ordered_summary,
        meta={
            "date": day.isoformat(),
            "count": len(ordered_summary),
            "specialties": specialties_meta_list,
            "clinics": clinics_meta_list,
        },
    )

# Patient detail view slots endpoint
@require_GET
def doctor_available_slots(request):
    date_str = request.GET.get("date")
    if not date_str:
        return err(E_VALIDATION, "date is required", status=400)

    day = parse_date(date_str)
    if day is None:
        return err(E_VALIDATION, "date must be in YYYY-MM-DD format", status=400)

    doctor_id_raw = request.GET.get("doctor_id") or request.GET.get("doctorId")
    if not doctor_id_raw:
        return err(E_VALIDATION, "doctor_id is required", status=400)
    try:
        doctor_id = int(doctor_id_raw)
    except (TypeError, ValueError):
        return err(E_VALIDATION, "doctor_id must be an integer", status=400)

    try:
        doctor = DoctorMA.objects.get(pk=doctor_id)
    except DoctorMA.DoesNotExist:
        return err(E_NOT_FOUND, "Doctor not found", status=404)

    specialty_links = (
        DoctorSpecialtyMA.objects
        .select_related("specialty")
        .filter(doctor_id=doctor.id)
    )
    doctor_specialties = [
        {"id": link.specialty.id, "name": link.specialty.name, "fee": getattr(link.specialty, "fee", None)}
        for link in specialty_links if getattr(link, "specialty", None)
    ]
    doctor_specialties.sort(key=lambda spec: (spec.get("name") or "").lower())

    # Phase 1: Show slots that have no appointment OR have only cancelled appointments
    # We need to exclude slots with ACTIVE appointments (cancelled_at IS NULL)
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

    clinic_param = request.GET.get("clinic") or request.GET.get("clinic_id") or request.GET.get("clinicId")
    if clinic_param:
        if clinic_param.isdigit():
            slots_qs = slots_qs.filter(clinic_id=int(clinic_param))
        else:
            slots_qs = slots_qs.filter(clinic__name__icontains=clinic_param)

    slots_qs = slots_qs.order_by("start_time")

    slots = []
    for availability in slots_qs:
        clinic_obj = availability.clinic
        start_time = availability.start_time
        end_time = availability.end_time
        if start_time and end_time:
            duration_minutes = int((end_time - start_time).total_seconds() // 60)
        else:
            duration_minutes = None
        slots.append({
            "id": availability.availability_id,
            "doctorId": doctor.id,
            "doctorName": doctor.name,
            "clinic": clinic_obj.name if clinic_obj else None,
            "clinicId": clinic_obj.clinic_id if clinic_obj else None,
            "address": getattr(clinic_obj, "address", None),
            "datetime": _local_iso(start_time),
            "displayDate": day.isoformat(),
            "end": _local_iso(end_time),
            "duration": duration_minutes,
            "specialties": doctor_specialties,
        })

    return ok(data=slots, meta={"date": day.isoformat(), "count": len(slots)})

@require_GET
def admin_appointment_list(request):
    _ensure_admin(request)

    status_filter = request.GET.get("status")
    billing_filter = request.GET.get("billing_status") or request.GET.get("billingStatus")
    doctor_filter = request.GET.get("doctor_id") or request.GET.get("doctorId")
    patient_filter = request.GET.get("patient")
    start_date = request.GET.get("start_date") or request.GET.get("startDate")
    end_date = request.GET.get("end_date") or request.GET.get("endDate")
    limit_raw = request.GET.get("limit")

    queryset = (
        AppointmentMA.objects
        .select_related(
            "patient",
            "availability",
            "availability__doctor",
            "availability__doctor__specialty",
            "availability__clinic",
            "specialty",
        )
        .order_by("-availability__start_time")
    )

    if status_filter and status_filter.strip().lower() != "all":
        status = status_filter.strip().lower()
        normalized_status = _APPOINTMENT_STATUS_LOOKUP.get(status)
        if normalized_status is None:
            raise DomainError(E_VALIDATION, "Invalid status filter", status=400)
        queryset = queryset.filter(status=normalized_status)

    if billing_filter and billing_filter.strip().lower() != "all":
        billing = billing_filter.strip().lower()
        queryset = queryset.filter(billing_status__iexact=billing)

    if doctor_filter:
        try:
            doctor_id = int(doctor_filter)
        except (TypeError, ValueError):
            raise DomainError(E_VALIDATION, "doctor_id must be an integer", status=400)
        queryset = queryset.filter(availability__doctor_id=doctor_id)

    if patient_filter:
        search = patient_filter.strip()
        if search:
            queryset = queryset.filter(
                Q(patient__name__icontains=search) |
                Q(patient__email__icontains=search) |
                Q(patient__phone__icontains=search)
            )

    if start_date:
        day = parse_date(start_date)
        if day is None:
            raise DomainError(E_VALIDATION, "startDate must be YYYY-MM-DD", status=400)
        queryset = queryset.filter(availability__start_time__date__gte=day)

    if end_date:
        day = parse_date(end_date)
        if day is None:
            raise DomainError(E_VALIDATION, "endDate must be YYYY-MM-DD", status=400)
        queryset = queryset.filter(availability__start_time__date__lte=day)

    limit = 50
    if limit_raw:
        try:
            limit_candidate = int(limit_raw)
            if limit_candidate <= 0:
                raise ValueError
            limit = min(limit_candidate, 200)
        except (TypeError, ValueError):
            raise DomainError(E_VALIDATION, "limit must be a positive integer", status=400)

    try:
        appointments = list(queryset[:limit])
    except (ProgrammingError, OperationalError) as exc:
        message = str(exc)
        pgcode = getattr(exc, "pgcode", None)
        if (
            pgcode == "42P01"
            or "does not exist" in message
            or "relation" in message
        ):
            return ok(
                data=[],
                meta={
                    "count": 0,
                    "limit": limit,
                    "warning": "Legacy medical_appointment.* tables not found; appointment list is empty.",
                },
            )
        raise
    data = [_serialize_appointment(appt) for appt in appointments]
    return ok(data=data, meta={"count": len(data), "limit": limit})

@require_http_methods(["GET", "PATCH"])
def admin_appointment_detail(request, appointment_id: int):
    _ensure_admin(request)

    try:
        appointment = (
            AppointmentMA.objects
            .select_related(
                "patient",
                "availability",
                "availability__doctor",
                "availability__doctor__specialty",
                "availability__clinic",
                "specialty",
            )
            .get(pk=appointment_id)
        )
    except AppointmentMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Appointment not found", status=404)
    except (ProgrammingError, OperationalError) as exc:
        message = str(exc)
        pgcode = getattr(exc, "pgcode", None)
        if (
            pgcode == "42P01"
            or "does not exist" in message
            or "relation" in message
        ):
            raise DomainError(
                E_NOT_FOUND,
                "Legacy medical_appointment.* tables not found; cannot fetch appointment detail.",
                status=503,
            )
        raise

    if request.method == "GET":
        return ok(data=_serialize_appointment(appointment))

    payload = _json_body(request)
    if not isinstance(payload, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    updates: list[str] = []

    if "status" in payload:
        raw_status = str(payload["status"]).strip().lower()
        normalized_status = _APPOINTMENT_STATUS_LOOKUP.get(raw_status)
        if normalized_status is None:
            raise DomainError(E_VALIDATION, "Invalid status value", status=400)
        if normalized_status != appointment.status:
            appointment.status = normalized_status
            updates.append("status")

    raw_billing = payload.get("billingStatus", payload.get("billing_status"))
    if raw_billing is not None:
        billing_value = str(raw_billing).strip()
        if not billing_value:
            raise DomainError(E_VALIDATION, "billingStatus cannot be empty", status=400)
        if (appointment.billing_status or "").lower() != billing_value.lower():
            # Default to title-case for readability when the value is alphabetical
            appointment.billing_status = billing_value.title() if billing_value.isalpha() else billing_value
            updates.append("billing_status")

    if "fee" in payload:
        raw_fee = payload.get("fee")
        if raw_fee in (None, ""):
            new_fee = 0.0
        else:
            try:
                new_fee = float(raw_fee)
            except (TypeError, ValueError):
                raise DomainError(E_VALIDATION, "fee must be a valid number", status=400)
            if new_fee < 0:
                raise DomainError(E_VALIDATION, "fee must be non-negative", status=400)
        if appointment.fee != new_fee:
            appointment.fee = new_fee
            updates.append("fee")

    if "currency" in payload:
        new_currency = (payload.get("currency") or "").strip()
        if not new_currency:
            raise DomainError(E_VALIDATION, "currency cannot be empty", status=400)
        if new_currency != appointment.currency:
            appointment.currency = new_currency
            updates.append("currency")

    paid_provided = "paidAt" in payload or "paid_at" in payload
    if paid_provided:
        raw_paid = payload.get("paidAt", payload.get("paid_at"))
        if raw_paid in (None, "", False):
            new_paid = None
        else:
            if isinstance(raw_paid, str):
                parsed_paid = parse_datetime(raw_paid)
            else:
                parsed_paid = None
            if parsed_paid is None:
                raise DomainError(E_VALIDATION, "paidAt must be an ISO datetime string", status=400)
            if timezone.is_naive(parsed_paid):
                parsed_paid = timezone.make_aware(parsed_paid, timezone.get_current_timezone())
            new_paid = parsed_paid
        if appointment.paid_at != new_paid:
            appointment.paid_at = new_paid
            updates.append("paid_at")

    # Auto-adjust paid_at when billing status changes and client did not provide explicit value
    if "billing_status" in updates and not paid_provided:
        billing_state = (appointment.billing_status or "").lower()
        if billing_state == "paid":
            if appointment.paid_at is None:
                appointment.paid_at = timezone.now()
                if "paid_at" not in updates:
                    updates.append("paid_at")
        else:
            if appointment.paid_at is not None:
                appointment.paid_at = None
                if "paid_at" not in updates:
                    updates.append("paid_at")

    if not updates:
        return ok(data=_serialize_appointment(appointment))

    with transaction.atomic():
        appointment.save(update_fields=updates)

    appointment.refresh_from_db()
    return ok(data=_serialize_appointment(appointment))
