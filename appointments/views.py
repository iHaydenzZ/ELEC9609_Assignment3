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
from common.exceptions import (
    DomainError,
    E_AUTH_REQUIRED,
    E_FORBIDDEN,
    E_NOT_IMPLEMENTED,
    E_VALIDATION,
    E_NOT_FOUND,
)
from accounts.models import DoctorMA, PatientMA
from clinics.models import ClinicMA, SpecialtyMA
from .models import AppointmentMA, AvailabilityMA

User = get_user_model()

_APPOINTMENT_STATUS_LOOKUP = {
    value.lower(): value
    for value, _ in AppointmentMA._meta.get_field("status").choices
}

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
def create_appointment(request):
    return err(E_NOT_IMPLEMENTED, "Appointment creation not implemented yet", status=501)

@require_http_methods(["GET"])
def list_my_appointments(request):
    return ok(data=[], meta={"page": 1, "page_size": 10, "total": 0})

# Doctor's appointment check (only doctor)
@require_GET
def doctor_schedule(request):
    """
    Return the schedule (booked appointments) for a given doctor on a specific day.
    Expects doctor_id (int) and optional date (YYYY-MM-DD, defaults to today).
    """
    doctor_id_raw = request.GET.get("doctor_id") or request.GET.get("doctorId")
    if not doctor_id_raw:
        return err(E_VALIDATION, "doctor_id is required", status=400)
    try:
        doctor_id = int(doctor_id_raw)
    except (TypeError, ValueError):
        return err(E_VALIDATION, "doctor_id must be an integer", status=400)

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

    appointments = (
        AppointmentMA.objects
        .select_related("availability__clinic", "patient", "specialty")
        .filter(
            availability__doctor_id=doctor.id,
            availability__start_time__date=day,
        )
        .order_by("availability__start_time")
    )

    data = []
    for appt in appointments:
        availability = appt.availability
        if availability is None:
            continue
        clinic = availability.clinic
        patient = appt.patient
        start_time = availability.start_time
        end_time = availability.end_time
        if start_time and end_time:
            duration_minutes = int((end_time - start_time).total_seconds() // 60)
        else:
            duration_minutes = None

        data.append({
            "id": appt.id,
            "datetime": start_time.isoformat() if start_time else None,
            "duration": duration_minutes,
            "status": (appt.status or "waiting").lower(),
            "appointmentType": getattr(appt.specialty, "name", None) or "Consultation",
            "clinic": getattr(clinic, "name", None),
            "clinicAddress": getattr(clinic, "address", None),
            "doctor": {
                "id": doctor.id,
                "name": doctor.name,
                "email": doctor.email,
            },
            "patient": {
                "id": getattr(patient, "id", None),
                "name": getattr(patient, "name", None),
                "phone": getattr(patient, "phone", None),
                "email": getattr(patient, "email", None),
            },
        })
    return ok(data=data, meta={"date": day.isoformat()})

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

    availabilities = (
        AvailabilityMA.objects
        .select_related("doctor__specialty", "clinic")
        .filter(
            start_time__date=day,
            available=True,
            appointment_ma__isnull=True,
        )
    )

    if clinic:
        if clinic.isdigit():
            availabilities = availabilities.filter(clinic_id=int(clinic))
        else:
            availabilities = availabilities.filter(clinic__name__icontains=clinic)

    if specialty:
        if specialty.isdigit():
            availabilities = availabilities.filter(doctor__specialty_id=int(specialty))
        else:
            availabilities = availabilities.filter(doctor__specialty__name__icontains=specialty)

    if doctor_name:
        availabilities = availabilities.filter(doctor__name__icontains=doctor_name)

    availabilities = availabilities.order_by("doctor_id", "start_time")

    summary_lookup: dict[int, dict] = {}
    ordered_summary: list[dict] = []
    for availability in availabilities:
        doctor = availability.doctor
        if doctor is None:
            continue
        clinic_obj = availability.clinic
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

        entry["remainingCount"] += 1
        slot_start = availability.start_time
        prev_best = entry.get("_next_slot")
        if prev_best is None or (slot_start and slot_start < prev_best):
            entry["_next_slot"] = slot_start
            clinic_obj = availability.clinic
            entry["clinic"] = getattr(clinic_obj, "name", None)
            entry["clinicId"] = getattr(clinic_obj, "clinic_id", None)
            entry["address"] = getattr(clinic_obj, "address", None)

    for entry in ordered_summary:
        next_slot = entry.pop("_next_slot", None)
        entry["nextSlot"] = next_slot.isoformat() if next_slot else None

    return ok(data=ordered_summary, meta={"date": day.isoformat(), "count": len(ordered_summary)})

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

    slots_qs = (
        AvailabilityMA.objects
        .select_related("clinic")
        .filter(
            doctor=doctor,
            available=True,
            appointment_ma__isnull=True,
            start_time__date=day,
        )
        .order_by("start_time")
    )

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
            "datetime": start_time.isoformat() if start_time else None,
            "end": end_time.isoformat() if end_time else None,
            "duration": duration_minutes,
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

