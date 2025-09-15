from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Roles(models.TextChoices):
        PATIENT = "PATIENT", "Patient"
        DOCTOR = "DOCTOR", "Doctor"

    role = models.CharField(
        max_length=10,
        choices=Roles.choices,
        default=Roles.PATIENT,
        help_text="User role for basic authorization."
    )

    def __str__(self):
        return f"{self.username} ({self.role})"
