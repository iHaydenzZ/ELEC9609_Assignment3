from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import secrets
import pyotp
from datetime import timedelta

class User(AbstractUser):
    class Roles(models.TextChoices):
        PATIENT = "Patient", "Patient"
        DOCTOR = "Doctor", "Doctor"
        ADMIN = "Admin", "Admin"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Roles.choices, default=Roles.PATIENT)

    def __str__(self):
        return f"{self.email} ({self.role})"

class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name='patient_profile')
    full_name = models.TextField()
    dob = models.DateField(null=True, blank=True)
    gender = models.TextField(null=True, blank=True)
    phone = models.TextField(null=True, blank=True)
    insurance_id = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~models.Q(full_name__regex=r'^\s*$'),
                name='chk_patient_name_nonblank'
            )
        ]

    def __str__(self):
        return f"Patient: {self.full_name}"

class DoctorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT, related_name='doctor_profile')
    license_no = models.TextField(null=True, blank=True)
    title = models.TextField(null=True, blank=True)
    years_experience = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(years_experience__gte=0),
                name='chk_years_experience_non_negative'
            )
        ]

    def __str__(self):
        return f"Doctor: {self.user.email}"

class MFASecret(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='mfa_secret')
    secret_key = models.CharField(max_length=32, unique=True)
    is_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    def generate_secret(self):
        self.secret_key = pyotp.random_base32()
        return self.secret_key

    def verify_token(self, token):
        return pyotp.TOTP(self.secret_key).verify(token, valid_window=1)

    def get_qr_code_url(self):
        """Return otpauth provisioning URI for QR code generation."""
        issuer = "ClinicMgmt"
        label = f"{issuer}:{self.user.email}"
        return pyotp.totp.TOTP(self.secret_key).provisioning_uri(name=label, issuer_name=issuer)

    def __str__(self):
        return f"MFA Secret for {self.user.email}"

class OTPCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otp_codes')
    code = models.CharField(max_length=6)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk:
            # Generate 6-digit code; store as zero-padded string
            self.code = f"{secrets.randbelow(1000000):06d}"
            # 5-minute expiry window
            self.expires_at = timezone.now() + timedelta(minutes=5)
        super().save(*args, **kwargs)

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at

    def mark_used(self):
        self.is_used = True
        self.save()

    def __str__(self):
        return f"OTP for {self.user.email}: {self.code}"

# --- Unmanaged models for custom schema medical_appointment ---
GENDER_CHOICES = (
    ("Male", "Male"),
    ("Female", "Female"),
)

ROLE_CHOICES = (
    ("Doctor", "Doctor"),
    ("Patient", "Patient"),
    ("Admin", "Admin"),
)

class PatientMA(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=30)
    date_of_birth = models.DateField(null=True, blank=True)
    email = models.CharField(max_length=300, unique=True)
    phone = models.CharField(max_length=30)
    password_hash = models.CharField(max_length=300)
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES, null=True, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'medical_appointment"."patient'
        indexes = [
            models.Index(fields=['phone'], name='idx_patient_phone'),
        ]

    def __str__(self):
        return f"{self.name} <{self.email}>"

class DoctorMA(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=30)
    email = models.CharField(max_length=300, unique=True)
    phone = models.CharField(max_length=30)
    password_hash = models.CharField(max_length=300)
    gender = models.CharField(max_length=6, choices=GENDER_CHOICES, null=True, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, null=True, blank=True)
    specialty = models.ForeignKey(
        'clinics.SpecialtyMA',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='specialty_id',
        related_name='doctors_ma'
    )
    specialties = models.ManyToManyField(
        'clinics.SpecialtyMA',
        through='DoctorSpecialtyMA',
        related_name='doctors_ma_many',
    )
    # Phase 1: Many-to-many relationship with clinics
    clinics = models.ManyToManyField(
        'clinics.ClinicMA',
        through='DoctorClinicMA',
        related_name='doctors_ma',
    )

    class Meta:
        managed = False
        db_table = 'medical_appointment"."doctor'
        indexes = [
            models.Index(fields=['phone'], name='idx_doctor_phone'),
        ]

    def __str__(self):
        return f"{self.name} <{self.email}>"

class DoctorClinicMA(models.Model):
    """Phase 1: Many-to-Many relationship between doctors and clinics"""
    id = models.AutoField(primary_key=True)
    doctor = models.ForeignKey(
        DoctorMA,
        on_delete=models.CASCADE,
        db_column='doctor_id',
        related_name='doctor_clinic_links'
    )
    clinic = models.ForeignKey(
        'clinics.ClinicMA',
        on_delete=models.CASCADE,
        db_column='clinic_id',
        related_name='doctor_clinic_links'
    )
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'medical_appointment"."doctor_clinics'
        unique_together = ('doctor', 'clinic')

    def __str__(self):
        return f"{self.doctor} @ {self.clinic}"

class DoctorSpecialtyMA(models.Model):
    id = models.AutoField(primary_key=True)
    doctor = models.ForeignKey(
        DoctorMA,
        on_delete=models.CASCADE,
        db_column='doctor_id',
        related_name='doctor_specialty_links'
    )
    specialty = models.ForeignKey(
        'clinics.SpecialtyMA',
        on_delete=models.CASCADE,
        db_column='specialty_id',
        related_name='doctor_specialty_links'
    )

    class Meta:
        managed = False
        db_table = 'medical_appointment"."doctor_specialties'
        unique_together = ('doctor', 'specialty')

    def __str__(self):
        return f"{self.doctor} → {self.specialty}"
