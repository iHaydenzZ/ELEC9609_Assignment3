# appointments/views.py
import json
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.views.decorators.http import require_http_methods, require_GET
from django.utils.dateparse import parse_date, parse_datetime
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.apps import apps
from common.responses import ok, err
from common.exceptions import (
    DomainError,
    E_AUTH_REQUIRED,
    E_FORBIDDEN,
    E_NOT_IMPLEMENTED,
    E_VALIDATION,
    E_NOT_FOUND,
)
from accounts.models import DoctorProfile

def _get_model(app_label: str, model_name: str):
    try:
        return apps.get_model(app_label, model_name)
    except Exception:
        return None

User = get_user_model()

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

def _serialize_appointment(appointment) -> dict:
    availability = appointment.availability
    clinic = availability.clinic if availability else None
    doctor = availability.doctor if availability else None
    doctor_user = getattr(doctor, "user", None)
    patient = appointment.patient
    patient_user = getattr(patient, "user", None)

    start_time = getattr(availability, "start_time", None)
    end_time = getattr(availability, "end_time", None)

    return {
        "id": appointment.id,
        "status": appointment.status,
        "billingStatus": appointment.billing_status,
        "feeCents": appointment.fee_cents,
        "currency": appointment.currency,
        "paidAt": appointment.paid_at.isoformat() if appointment.paid_at else None,
        "externalRef": appointment.external_ref or "",
        "createdAt": appointment.created_at.isoformat() if appointment.created_at else None,
        "startTime": start_time.isoformat() if start_time else None,
        "endTime": end_time.isoformat() if end_time else None,
        "patient": {
            "id": patient.id if patient else None,
            "name": getattr(patient, "full_name", None),
            "email": patient_user.email if patient_user else None,
            "phone": getattr(patient, "phone", None),
        },
        "doctor": {
            "id": doctor.id if doctor else None,
            "name": doctor_user.get_full_name() if doctor_user else None,
            "email": doctor_user.email if doctor_user else None,
            "title": getattr(doctor, "title", None),
        },
        "clinic": {
            "id": clinic.id if clinic else None,
            "name": getattr(clinic, "name", None),
            "address": getattr(clinic, "address", None),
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
    doctor_id = request.GET.get("doctor_id")
    if not doctor_id:
        return err(E_VALIDATION, "doctor_id is required", status=400)
    try:
        doctor_id = int(doctor_id)
    except (TypeError, ValueError):
        return err(E_VALIDATION, "doctor_id must be an integer", status=400)

    try:
        doctor = DoctorProfile.objects.select_related("user").get(pk=doctor_id, is_active=True)
    except DoctorProfile.DoesNotExist:
        return err(E_NOT_FOUND, "Doctor not found or inactive", status=404)

    date_str = request.GET.get("date")
    if date_str:
        day = parse_date(date_str)
        if day is None:
            return err(E_VALIDATION, "date must be in YYYY-MM-DD format", status=400)
    else:
        day = timezone.localdate()

    # Load booked appointments for the doctor on the target day
    Appointment = _get_model("appointments", "Appointment")
    if Appointment is None:
        return err(E_NOT_IMPLEMENTED, "Appointments model not available", status=501)

    appointments = (
        Appointment.objects
        .select_related(
            "availability__clinic",
            "availability__doctor__user",
            "patient__user",
        )
        .filter(
            availability__doctor_id=doctor.id,
            availability__start_time__date=day,
            availability__is_active=True,
        )
        .order_by("availability__start_time")
    )

    status_map = {
        Appointment.Status.CANCELED: "cancelled",
        Appointment.Status.SCHEDULED: "scheduled",
        Appointment.Status.COMPLETED: "completed",
        Appointment.Status.NO_SHOW: "no_show",
    }

    data = []
    for appt in appointments:
        # Each appointment is linked to exactly one availability slot for that doctor
        availability = appt.availability
        clinic = availability.clinic
        patient = appt.patient
        # Safely access the related user object on the patient profile (may be missing in edge cases)
        patient_user = getattr(patient, "user", None)
        duration_minutes = int((availability.end_time - availability.start_time).total_seconds() // 60)

        data.append({
            "id": appt.id,
            "datetime": availability.start_time.isoformat(),
            "duration": duration_minutes,
            "status": status_map.get(appt.status, "scheduled"),
            "appointmentType": "Consultation",
            "clinic": clinic.name if clinic else None,
            "clinicAddress": getattr(clinic, "address", None),
            "doctor": {
                "id": doctor.id,
                "name": doctor.user.get_full_name() or doctor.user.email,
            },
            "patient": {
                "id": patient.id,
                "name": patient.full_name,
                "phone": patient.phone,
                "email": patient_user.email if patient_user else None,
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

    Availability = _get_model("appointments", "Availability")
    if Availability is None:
        return ok(data=[], meta={"date": day.isoformat(), "count": 0})

    availabilities = (
        Availability.objects
        .select_related("doctor__user", "clinic")
        .filter(
            is_active=True,
            appointment__isnull=True,
            start_time__date=day,
        )
    )

    if clinic:
        if clinic.isdigit():
            availabilities = availabilities.filter(clinic_id=int(clinic))
        else:
            availabilities = availabilities.filter(clinic__name__icontains=clinic)

    # Specialty filter not supported (no DoctorSpecialty model in current schema)

    if doctor_name:
        availabilities = availabilities.filter(
            Q(doctor__user__first_name__icontains=doctor_name) |
            Q(doctor__user__last_name__icontains=doctor_name) |
            Q(doctor__user__email__icontains=doctor_name)
        )

    availabilities = availabilities.order_by("doctor_id", "start_time")

    summary_lookup: dict[int, dict] = {}
    ordered_summary: list[dict] = []
    for availability in availabilities:
        doctor = availability.doctor
        doctor_user = doctor.user
        clinic_obj = availability.clinic
        doc_id = doctor.id

        entry = summary_lookup.get(doc_id)
        if entry is None:
            specialty_names = []
            primary_specialty = specialty_names[0] if specialty_names else None

            entry = {
                "doctorId": doc_id,
                "doctorName": doctor_user.get_full_name() or doctor_user.email,
                "doctorTitle": doctor.title,
                "specialty": primary_specialty,
                "specialties": specialty_names,
                "clinic": clinic_obj.name if clinic_obj else None,
                "clinicId": clinic_obj.id if clinic_obj else None,
                "address": getattr(clinic_obj, "address", None),
                "remainingCount": 0,
                "_next_slot": availability.start_time,
            }
            summary_lookup[doc_id] = entry
            ordered_summary.append(entry)

        entry["remainingCount"] += 1
        if availability.start_time < entry["_next_slot"]:
            entry["_next_slot"] = availability.start_time
            clinic_obj = availability.clinic
            entry["clinic"] = clinic_obj.name if clinic_obj else None
            entry["clinicId"] = clinic_obj.id if clinic_obj else None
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
        doctor = DoctorProfile.objects.select_related("user").get(pk=doctor_id, is_active=True)
    except DoctorProfile.DoesNotExist:
        return err(E_NOT_FOUND, "Doctor not found or inactive", status=404)

    Availability = _get_model("appointments", "Availability")
    if Availability is None:
        return ok(data=[], meta={"date": day.isoformat(), "count": 0})

    slots_qs = (
        Availability.objects
        .select_related("clinic")
        .filter(
            doctor=doctor,
            is_active=True,
            appointment__isnull=True,
            start_time__date=day,
        )
        .order_by("start_time")
    )

    slots = []
    for availability in slots_qs:
        clinic_obj = availability.clinic
        duration_minutes = int(
            (availability.end_time - availability.start_time).total_seconds() // 60
        )
        slots.append({
            "id": availability.id,
            "doctorId": doctor.id,
            "doctorName": doctor.user.get_full_name() or doctor.user.email,
            "clinic": clinic_obj.name if clinic_obj else None,
            "clinicId": clinic_obj.id if clinic_obj else None,
            "address": getattr(clinic_obj, "address", None),
            "datetime": availability.start_time.isoformat(),
            "end": availability.end_time.isoformat(),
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

    Appointment = _get_model("appointments", "Appointment")
    if Appointment is None:
        return ok(data=[], meta={"count": 0, "limit": 0})

    queryset = (
        Appointment.objects
        .select_related(
            "patient",
            "patient__user",
            "availability",
            "availability__doctor",
            "availability__doctor__user",
            "availability__clinic",
        )
        .order_by("-availability__start_time")
    )

    if status_filter:
        status = status_filter.strip().lower()
        valid_statuses = {choice for choice, _ in Appointment.Status.choices}
        if status not in valid_statuses:
            raise DomainError(E_VALIDATION, "Invalid status filter", status=400)
        queryset = queryset.filter(status=status)

    if billing_filter:
        billing = billing_filter.strip().lower()
        valid_billing = {choice for choice, _ in Appointment.BillingStatus.choices}
        if billing not in valid_billing:
            raise DomainError(E_VALIDATION, "Invalid billing_status filter", status=400)
        queryset = queryset.filter(billing_status=billing)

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
                Q(patient__full_name__icontains=search) |
                Q(patient__user__email__icontains=search)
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

    appointments = list(queryset[:limit])
    data = [_serialize_appointment(appt) for appt in appointments]
    return ok(data=data, meta={"count": len(data), "limit": limit})

@require_http_methods(["GET", "PATCH"])
def admin_appointment_detail(request, appointment_id: int):
    admin_user = _ensure_admin(request)

    Appointment = _get_model("appointments", "Appointment")
    AppointmentAudit = _get_model("appointments", "AppointmentAudit")
    if Appointment is None or AppointmentAudit is None:
        raise DomainError(E_NOT_IMPLEMENTED, "Appointments models not available", status=501)

    try:
        appointment = (
            Appointment.objects
            .select_related(
                "patient",
                "patient__user",
                "availability",
                "availability__doctor",
                "availability__doctor__user",
                "availability__clinic",
            )
            .get(pk=appointment_id)
        )
    except Appointment.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Appointment not found", status=404)

    if request.method == "GET":
        return ok(data=_serialize_appointment(appointment))

    payload = _json_body(request)
    if not isinstance(payload, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    valid_statuses = {choice for choice, _ in Appointment.Status.choices}
    valid_billing = {choice for choice, _ in Appointment.BillingStatus.choices}

    updates = {}
    old_values = {}

    if "status" in payload:
        new_status = str(payload["status"]).lower()
        if new_status not in valid_statuses:
            raise DomainError(E_VALIDATION, "Invalid status value", status=400)
        if new_status != appointment.status:
            old_values["status"] = appointment.status
            updates["status"] = new_status
            appointment.status = new_status

    if "billingStatus" in payload or "billing_status" in payload:
        raw_billing = payload.get("billingStatus", payload.get("billing_status"))
        new_billing = str(raw_billing).lower()
        if new_billing not in valid_billing:
            raise DomainError(E_VALIDATION, "Invalid billing status value", status=400)
        if new_billing != appointment.billing_status:
            old_values["billing_status"] = appointment.billing_status
            updates["billing_status"] = new_billing
            appointment.billing_status = new_billing

    if "feeCents" in payload or "fee_cents" in payload:
        raw_fee = payload.get("feeCents", payload.get("fee_cents"))
        if raw_fee in (None, ""):
            new_fee = 0
        else:
            try:
                new_fee = int(raw_fee)
            except (TypeError, ValueError):
                raise DomainError(E_VALIDATION, "feeCents must be an integer", status=400)
            if new_fee < 0:
                raise DomainError(E_VALIDATION, "feeCents must be non-negative", status=400)
        if new_fee != appointment.fee_cents:
            old_values["fee_cents"] = appointment.fee_cents
            updates["fee_cents"] = new_fee
            appointment.fee_cents = new_fee

    if "externalRef" in payload or "external_ref" in payload:
        raw_ref = payload.get("externalRef", payload.get("external_ref"))
        new_ref = (raw_ref or "").strip() or None
        if new_ref != appointment.external_ref:
            old_values["external_ref"] = appointment.external_ref
            updates["external_ref"] = new_ref
            appointment.external_ref = new_ref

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
        if new_paid != appointment.paid_at:
            old_values["paid_at"] = appointment.paid_at.isoformat() if appointment.paid_at else None
            updates["paid_at"] = new_paid.isoformat() if new_paid else None
            appointment.paid_at = new_paid

    # Auto-manage paid_at when billing status flips (if no explicit paidAt supplied)
    if "billing_status" in updates and not paid_provided:
        if appointment.billing_status == Appointment.BillingStatus.PAID:
            old_values.setdefault("paid_at", appointment.paid_at.isoformat() if appointment.paid_at else None)
            appointment.paid_at = timezone.now()
            updates["paid_at"] = appointment.paid_at.isoformat()
        elif appointment.billing_status == Appointment.BillingStatus.UNPAID:
            if appointment.paid_at is not None:
                old_values.setdefault("paid_at", appointment.paid_at.isoformat())
            appointment.paid_at = None
            updates["paid_at"] = None

    if not updates:
        return ok(data=_serialize_appointment(appointment))

    update_fields = []
    if "status" in updates:
        update_fields.append("status")
    if "billing_status" in updates:
        update_fields.append("billing_status")
    if "fee_cents" in updates:
        update_fields.append("fee_cents")
    if "external_ref" in updates:
        update_fields.append("external_ref")
    if "paid_at" in updates:
        update_fields.append("paid_at")

    with transaction.atomic():
        appointment.save(update_fields=update_fields or None)
        AppointmentAudit.objects.create(
            appointment=appointment,
            actor_user=admin_user,
            action="admin_update",
            old_values=old_values or None,
            new_values=updates or None,
        )

    appointment.refresh_from_db()
    return ok(data=_serialize_appointment(appointment))

