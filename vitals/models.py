from django.conf import settings
from django.db import models

from visits.models import Visit


class Vitals(models.Model):
    visit = models.OneToOneField(Visit, on_delete=models.CASCADE, related_name='vitals')
    bp_systolic = models.PositiveIntegerField(null=True, blank=True)
    bp_diastolic = models.PositiveIntegerField(null=True, blank=True)
    temperature_f = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    pulse = models.PositiveIntegerField(null=True, blank=True, help_text='beats per minute')
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    spo2 = models.PositiveIntegerField(null=True, blank=True, help_text='%')
    symptoms = models.TextField(blank=True, help_text='Presenting symptoms / complaints')
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='vitals_recorded'
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Vitals for {self.visit.token_number}"
