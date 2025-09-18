from django.db import models

class Clinic(models.Model):
    name = models.TextField()
    address = models.TextField(null=True, blank=True)
    phone = models.TextField(null=True, blank=True)
    opening_hours = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~models.Q(name__regex=r'^\s*$'),
                name='chk_clinic_name_nonblank'
            )
        ]
        indexes = [
            models.Index(fields=['name'], name='idx_clinic_name_ci'),
        ]

    def __str__(self):
        return self.name

class Specialty(models.Model):
    name = models.TextField()
    description = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~models.Q(name__regex=r'^\s*$'),
                name='chk_specialty_name_nonblank'
            )
        ]
        indexes = [
            models.Index(fields=['name'], name='idx_specialty_name_ci'),
        ]

    def __str__(self):
        return self.name

class DoctorClinic(models.Model):
    doctor = models.ForeignKey(
        'accounts.DoctorProfile',
        on_delete=models.CASCADE,
        related_name='doctor_clinics'
    )
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name='doctor_clinics'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['doctor', 'clinic']

    def __str__(self):
        return f"{self.doctor} at {self.clinic}"

class DoctorSpecialty(models.Model):
    doctor = models.ForeignKey(
        'accounts.DoctorProfile',
        on_delete=models.CASCADE,
        related_name='doctor_specialties'
    )
    specialty = models.ForeignKey(
        Specialty,
        on_delete=models.CASCADE,
        related_name='doctor_specialties'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['doctor', 'specialty']

    def __str__(self):
        return f"{self.doctor} - {self.specialty}"
