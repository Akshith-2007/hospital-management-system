from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Patient


class PatientRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    dob = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    gender = forms.ChoiceField(choices=[('', '—')] + Patient._meta.get_field('gender').choices, required=False)
    blood_group = forms.CharField(max_length=5, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)
    allergies = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)
    chronic_conditions = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=commit)
        Patient.objects.create(
            user=user,
            full_name=self.cleaned_data['full_name'],
            email=self.cleaned_data['email'],
            phone=self.cleaned_data.get('phone', ''),
            dob=self.cleaned_data.get('dob'),
            gender=self.cleaned_data.get('gender', ''),
            blood_group=self.cleaned_data.get('blood_group', ''),
            address=self.cleaned_data.get('address', ''),
            allergies=self.cleaned_data.get('allergies', ''),
            chronic_conditions=self.cleaned_data.get('chronic_conditions', ''),
        )
        return user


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
