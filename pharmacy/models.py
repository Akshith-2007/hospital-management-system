from django.conf import settings
from django.db import models

from hospitals.models import Hospital
from visits.models import Visit


class Inventory(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='inventory')
    medicine_name = models.CharField(max_length=150)
    stock_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Inventory'
        ordering = ['medicine_name']
        unique_together = ('hospital', 'medicine_name')

    def __str__(self):
        return f"{self.medicine_name} ({self.stock_count} in stock)"


class DispenseRecord(models.Model):
    visit = models.OneToOneField(Visit, on_delete=models.CASCADE, related_name='dispense_record')
    dispensed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    dispensed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dispense record for {self.visit.token_number}"
