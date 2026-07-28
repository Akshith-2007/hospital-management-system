from django.contrib.auth.models import User
from django.db import models


class Hospital(models.Model):
    name = models.CharField(max_length=150, unique=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class StaffProfile(models.Model):
    """Links non-doctor staff (Attender, LabTech, Pharmacist, HospitalAdmin) to
    their hospital. Doctors don't need this — a Doctor's hospital is already
    derived via doctor.department.hospital."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='staff')

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} @ {self.hospital}"
