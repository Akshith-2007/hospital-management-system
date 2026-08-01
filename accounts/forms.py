from django import forms

from .models import Patient


class PatientQuickForm(forms.ModelForm):
    """Used by the attender to register a walk-in patient (no login account)."""

    class Meta:
        model = Patient
        fields = [
            'full_name', 'dob', 'gender', 'phone', 'email', 'address',
            'blood_group', 'allergies', 'chronic_conditions',
        ]
        widgets = {
            'dob': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
            'allergies': forms.Textarea(attrs={'rows': 2}),
            'chronic_conditions': forms.Textarea(attrs={'rows': 2}),
        }
