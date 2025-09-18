from django.db import models
from django.core.validators import RegexValidator

class Availability(models.Model):
    doctor = models.ForeignKey(
        'accounts.DoctorProfile',
        on_delete=models.PROTECT,
        related_name='availabilities'
    )
    clinic = models.ForeignKey(
        'clinics.Clinic',
        on_delete=models.PROTECT,
        related_name='availabilities'
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(end_time__gt=models.F('start_time')),
                name='chk_availability_time_order'
            ),
            models.CheckConstraint(
                check=models.Q(end_time__gte=models.F('start_time') + models.Value('00:05:00')),
                name='chk_availability_min_len'
            )
        ]
        indexes = [
            models.Index(fields=['doctor', 'start_time'], name='idx_avail_doctor_start'),
            models.Index(fields=['clinic', 'start_time'], name='idx_avail_clinic_start'),
        ]

    def __str__(self):
        return f"{self.doctor} at {self.clinic} - {self.start_time} to {self.end_time}"

class Appointment(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'Scheduled'
        COMPLETED = 'completed', 'Completed'
        CANCELED = 'canceled', 'Canceled'
        NO_SHOW = 'no_show', 'No Show'

    class BillingStatus(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PAID = 'paid', 'Paid'

    patient = models.ForeignKey(
        'accounts.PatientProfile',
        on_delete=models.PROTECT,
        related_name='appointments'
    )
    availability = models.OneToOneField(
        Availability,
        on_delete=models.PROTECT,
        related_name='appointment'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED
    )
    
    # Payment snapshot
    fee_cents = models.IntegerField(default=0)
    currency = models.CharField(
        max_length=3,
        default='AUD',
        validators=[RegexValidator(
            regex=r'^[A-Z]{3}$',
            message='Currency must be a 3-letter uppercase code'
        )]
    )
    billing_status = models.CharField(
        max_length=10,
        choices=BillingStatus.choices,
        default=BillingStatus.UNPAID
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    external_ref = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(fee_cents__gte=0),
                name='chk_fee_cents_non_negative'
            ),
            models.CheckConstraint(
                check=(
                    (models.Q(billing_status='paid') & models.Q(external_ref__isnull=False)) |
                    models.Q(billing_status='unpaid')
                ),
                name='chk_paid_external_ref'
            )
        ]
        indexes = [
            models.Index(fields=['patient'], name='idx_appt_patient'),
            models.Index(fields=['availability'], name='idx_appt_availability'),
            models.Index(fields=['-created_at'], name='idx_appt_created'),
            models.Index(fields=['patient', '-created_at'], name='idx_appt_patient_unpaid'),
        ]

    def __str__(self):
        return f"Appointment: {self.patient} with {self.availability.doctor} at {self.availability.start_time}"

class AppointmentAudit(models.Model):
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )
    actor_user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='appointment_audits'
    )
    action = models.TextField()
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['appointment', '-created_at'], name='idx_appt_audit_appt_time'),
            models.Index(fields=['actor_user', '-created_at'], name='idx_appt_audit_actor_time'),
        ]

    def __str__(self):
        return f"Audit: {self.action} on {self.appointment} by {self.actor_user}"
