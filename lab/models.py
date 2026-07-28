from django.conf import settings
from django.db import models

from doctors.models import Doctor
from visits.models import Visit

LAB_ORDER_STATUS_CHOICES = [
    ('pending-consent', 'Pending Patient Consent'),
    ('ordered', 'Ordered'),
    ('in-progress', 'In Progress'),
    ('completed', 'Completed'),
    ('declined', 'Declined by Patient'),
]


class LabOrder(models.Model):
    visit = models.OneToOneField(Visit, on_delete=models.CASCADE, related_name='lab_order')
    ordered_by = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name='lab_orders')
    patient_consent = models.BooleanField(null=True, blank=True, help_text='Null = awaiting decision')
    status = models.CharField(max_length=20, choices=LAB_ORDER_STATUS_CHOICES, default='pending-consent')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Lab order for {self.visit.token_number}"


class LabTestItem(models.Model):
    lab_order = models.ForeignKey(LabOrder, on_delete=models.CASCADE, related_name='tests')
    test_name = models.CharField(max_length=150)

    def __str__(self):
        return self.test_name


class LabResult(models.Model):
    lab_order = models.OneToOneField(LabOrder, on_delete=models.CASCADE, related_name='result')
    result_text = models.TextField(blank=True)
    result_file = models.FileField(upload_to='lab_results/', null=True, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Result for {self.lab_order.visit.token_number}"
