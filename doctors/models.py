from django.contrib.auth.models import User
from django.db import models

from hospitals.models import Hospital


class Department(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='departments')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        unique_together = ('hospital', 'name')

    def __str__(self):
        return f"{self.name} ({self.hospital.name})"


class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='doctors')
    specialization = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ['department__name', 'user__first_name']

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username} ({self.department.name})"


class DoctorSlot(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='slots')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ('doctor', 'date', 'start_time')

    def __str__(self):
        status = 'booked' if self.is_booked else 'open'
        return f"{self.doctor} {self.date} {self.start_time.strftime('%H:%M')} ({status})"
