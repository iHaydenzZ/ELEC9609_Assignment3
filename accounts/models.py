from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone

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
