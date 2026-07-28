from django import forms
from django.forms import inlineformset_factory

from .models import Medicine, Prescription


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'General notes / advice'})}


MedicineFormSet = inlineformset_factory(
    Prescription, Medicine,
    fields=['name', 'dosage', 'frequency', 'duration', 'instructions'],
    extra=3, can_delete=True,
)
