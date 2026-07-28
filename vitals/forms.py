from django import forms

from .models import Vitals


class VitalsForm(forms.ModelForm):
    class Meta:
        model = Vitals
        fields = [
            'bp_systolic', 'bp_diastolic', 'temperature_f', 'pulse',
            'weight_kg', 'height_cm', 'spo2', 'symptoms',
        ]
        widgets = {
            'symptoms': forms.Textarea(attrs={'rows': 3}),
        }
