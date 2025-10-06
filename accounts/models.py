from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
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
    role = models.CharField(
        max_length=10,
        choices=Roles.choices,
        default=Roles.PATIENT,
        help_text="User role for basic authorization."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email} ({self.role})"

class PatientProfile(models.Model):
    user = models.OneToOneField(
        User, 
        on_delete=models.PROTECT, 
        related_name='patient_profile'
    )
    full_name = models.TextField()
    dob = models.DateField(null=True, blank=True)
    gender = models.TextField(null=True, blank=True)
    phone = models.TextField(null=True, blank=True)
    insurance_id = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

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
    user = models.OneToOneField(
        User, 
        on_delete=models.PROTECT, 
        related_name='doctor_profile'
    )
    license_no = models.TextField(null=True, blank=True)
    title = models.TextField(null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    years_experience = models.IntegerField(
        null=True, 
        blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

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
    """MFA Secret for TOTP authentication"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='mfa_secret'
    )
    secret_key = models.CharField(max_length=32, unique=True)
    is_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    def generate_secret(self):
        """Generate a new TOTP secret"""
        self.secret_key = pyotp.random_base32()
        return self.secret_key

    def get_qr_code_url(self):
        """Get QR code URL for authenticator apps"""
        totp = pyotp.TOTP(self.secret_key)
        return totp.provisioning_uri(
            name=self.user.email,
            issuer_name="Dental Clinic"
        )

    def verify_token(self, token):
        """Verify TOTP token"""
        totp = pyotp.TOTP(self.secret_key)
        return totp.verify(token, valid_window=1)

    def __str__(self):
        return f"MFA Secret for {self.user.email}"

class OTPCode(models.Model):
    """Temporary OTP codes for email-based MFA"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='otp_codes'
    )
    code = models.CharField(max_length=6)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk:  # Only on creation
            self.code = secrets.randbelow(900000) + 100000  # 6-digit code
            self.expires_at = timezone.now() + timedelta(minutes=5)  # 5 minutes expiry
        super().save(*args, **kwargs)

    def is_valid(self):
        """Check if OTP is valid and not expired"""
        return not self.is_used and timezone.now() < self.expires_at

    def mark_used(self):
        """Mark OTP as used"""
        self.is_used = True
        self.save()

    def __str__(self):
        return f"OTP for {self.user.email}: {self.code}"
