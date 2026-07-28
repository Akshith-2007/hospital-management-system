from django.conf import settings
from django.db import models, transaction

from accounts.models import Patient
from doctors.models import Department, Doctor, DoctorSlot
from hospitals.models import Hospital

STATUS_CHOICES = [
    ('checked-in', 'Checked In'),
    ('vitals-done', 'Vitals Done'),
    ('in-consultation', 'In Consultation'),
    ('test-pending', 'Test Pending'),
    ('test-completed', 'Test Completed'),
    ('completed', 'Completed'),
]

SOURCE_CHOICES = [
    ('online', 'Online'),
    ('walk-in', 'Walk-in'),
]


class TokenCounter(models.Model):
    """One row per (department, date); locked+incremented to hand out
    collision-free sequential token numbers under concurrent check-ins."""
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    date = models.DateField()
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('department', 'date')

    def __str__(self):
        return f"{self.department} {self.date}: {self.last_number}"


class Visit(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.PROTECT, related_name='visits')
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='visits')
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name='visits')
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='visits')
    slot = models.ForeignKey(
        DoctorSlot, on_delete=models.SET_NULL, null=True, blank=True, related_name='visits'
    )
    visit_date = models.DateField()
    token_number = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='checked-in')
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='walk-in')
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='visits_checked_in'
    )
    diagnosis_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['visit_date', 'token_number']
        unique_together = ('department', 'visit_date', 'token_number')

    def __str__(self):
        return f"{self.token_number} - {self.patient.full_name} ({self.visit_date})"

    @staticmethod
    def generate_token(department, visit_date):
        """Atomically reserve the next sequential token number for this
        department+date. Safe under concurrent check-ins."""
        with transaction.atomic():
            counter, _ = TokenCounter.objects.select_for_update().get_or_create(
                department=department, date=visit_date
            )
            counter.last_number += 1
            counter.save(update_fields=['last_number'])
            return f"D{department.id}-{counter.last_number:03d}"
