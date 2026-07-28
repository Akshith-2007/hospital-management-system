from django.contrib.auth.models import User
from django.db import models

GENDER_CHOICES = [
    ('M', 'Male'),
    ('F', 'Female'),
    ('O', 'Other'),
]


class Patient(models.Model):
    """A patient record. `user` is set for patients who registered/logged in;
    it is left null for walk-in guests registered by an attender at the desk."""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='patient_profile', null=True, blank=True
    )
    full_name = models.CharField(max_length=150)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    blood_group = models.CharField(max_length=5, blank=True)
    allergies = models.TextField(blank=True)
    chronic_conditions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return self.full_name

    @property
    def is_guest(self):
        return self.user_id is None
