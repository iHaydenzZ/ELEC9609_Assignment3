from django.db import models

class AvailabilityMA(models.Model):
    availability_id = models.IntegerField(primary_key=True)
    doctor = models.ForeignKey(
        'accounts.DoctorMA',
        on_delete=models.CASCADE,
        db_column='doctor_id',
        related_name='availabilities_ma'
    )
    clinic = models.ForeignKey(
        'clinics.ClinicMA',
        on_delete=models.CASCADE,
        db_column='clinic_id',
        related_name='availabilities_ma'
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    available = models.BooleanField()
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'medical_appointment"."availabilities'
        constraints = [
            models.CheckConstraint(
                check=models.Q(end_time__gt=models.F('start_time')),
                name='chk_ma_availability_time_order'
            )
        ]
        indexes = [
            models.Index(fields=['doctor', 'start_time'], name='idx_ma_avail_doctor_time'),
            models.Index(fields=['clinic', 'start_time'], name='idx_ma_avail_clinic_time'),
        ]

    def __str__(self):
        return f"{self.doctor} at {self.clinic} - {self.start_time} to {self.end_time}"

APPOINTMENT_STATUS_CHOICES = (
    ("Waiting", "Waiting"),
    ("Finished", "Finished"),
)

class AppointmentMA(models.Model):
    id = models.IntegerField(primary_key=True)
    patient = models.ForeignKey(
        'accounts.PatientMA',
        on_delete=models.CASCADE,
        db_column='patient_id',
        related_name='appointments_ma'
    )
    availability = models.OneToOneField(
        AvailabilityMA,
        on_delete=models.RESTRICT,
        db_column='availability_id',
        related_name='appointment_ma'
    )
    status = models.CharField(max_length=20, choices=APPOINTMENT_STATUS_CHOICES, null=True, blank=True)
    specialty = models.ForeignKey(
        'clinics.SpecialtyMA',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='specialty_id',
        related_name='appointments_ma'
    )
    fee = models.FloatField()
    currency = models.CharField(max_length=300)
    billing_status = models.CharField(max_length=300)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()
    # Phase 1: Cancellation tracking fields
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        'accounts.PatientMA',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='cancelled_by_id',
        related_name='cancelled_appointments_ma'
    )
    cancellation_reason = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'medical_appointment"."appointments'
        constraints = [
            models.CheckConstraint(check=models.Q(fee__gte=0), name='chk_ma_appt_fee_nonneg'),
        ]
        indexes = [
            models.Index(fields=['patient', 'created_at'], name='idx_ma_appt_patient_created'),
            models.Index(fields=['status'], name='idx_ma_appt_status'),
        ]

    def __str__(self):
        return f"Appointment #{self.id} for {self.patient}"
