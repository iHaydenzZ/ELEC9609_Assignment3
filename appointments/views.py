# appointments/views.py
from datetime import timedelta
from django.db.models import Prefetch, Q
from django.views.decorators.http import require_http_methods, require_GET
from django.utils.dateparse import parse_date
from django.utils import timezone
from common.responses import ok, err
from common.exceptions import E_NOT_IMPLEMENTED, E_VALIDATION, E_NOT_FOUND
from accounts.models import DoctorProfile
from clinics.models import DoctorSpecialty
from .models import Appointment, Availability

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

    availabilities = (
        Availability.objects
        .select_related("doctor__user", "clinic")
        .prefetch_related(
            Prefetch(
                "doctor__doctor_specialties",
                queryset=DoctorSpecialty.objects.select_related("specialty"),
            )
        )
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

    if specialty:
        availabilities = availabilities.filter(
            doctor__doctor_specialties__specialty__name__icontains=specialty
        )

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
            specialty_names = [
                ds.specialty.name
                for ds in doctor.doctor_specialties.all()
                if ds.specialty
            ]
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

