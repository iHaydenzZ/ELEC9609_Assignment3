from django.db import models

class SpecialtyMA(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=30)
    description = models.CharField(max_length=300)
    fee = models.FloatField()

    class Meta:
        managed = False
        db_table = 'medical_appointment"."specialty'
        constraints = [
            models.CheckConstraint(check=models.Q(fee__gte=0), name='chk_specialty_fee_nonneg'),
        ]

    def __str__(self):
        return self.name

class ClinicMA(models.Model):
    clinic_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=300)
    address = models.CharField(max_length=300, null=True, blank=True)
    phone = models.CharField(max_length=30, null=True, blank=True)
    opening_hours = models.CharField(max_length=300, null=True, blank=True)
    doctor = models.ForeignKey(
        'accounts.DoctorMA',
        on_delete=models.RESTRICT,
        db_column='doctor_id',
        related_name='clinics_ma'
    )

    class Meta:
        managed = False
        db_table = 'medical_appointment"."clinics'

    def __str__(self):
        return self.name
