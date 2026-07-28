from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from core.roles import ATTENDER, DOCTOR, HOSPITAL_ADMIN, LAB_TECH, PHARMACIST
from doctors.models import Department, Doctor

from .models import Hospital, StaffProfile

STAFF_ROLE_CHOICES = [
    (ATTENDER, 'Attender / Receptionist'),
    (DOCTOR, 'Doctor'),
    (LAB_TECH, 'Lab Technician'),
    (PHARMACIST, 'Pharmacist'),
    (HOSPITAL_ADMIN, 'Hospital Admin'),
]


class HospitalRegistrationForm(UserCreationForm):
    hospital_name = forms.CharField(max_length=150, label='Hospital / company name')
    hospital_address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=False)
    hospital_phone = forms.CharField(max_length=20, required=False)
    hospital_email = forms.EmailField(required=False)
    email = forms.EmailField(required=True, label='Your email (admin login)')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def clean_hospital_name(self):
        name = self.cleaned_data['hospital_name']
        if Hospital.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("A hospital with this name is already registered.")
        return name

    def save(self, commit=True):
        user = super().save(commit=commit)
        hospital = Hospital.objects.create(
            name=self.cleaned_data['hospital_name'],
            address=self.cleaned_data.get('hospital_address', ''),
            phone=self.cleaned_data.get('hospital_phone', ''),
            email=self.cleaned_data.get('hospital_email', ''),
        )
        StaffProfile.objects.create(user=user, hospital=hospital)
        return user, hospital


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description']


class StaffCreateForm(UserCreationForm):
    role = forms.ChoiceField(choices=STAFF_ROLE_CHOICES)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    department = forms.ModelChoiceField(queryset=Department.objects.none(), required=False,
                                         help_text='Required for Doctor role')
    specialization = forms.CharField(max_length=150, required=False)
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, hospital=None, **kwargs):
        super().__init__(*args, **kwargs)
        if hospital is not None:
            self.fields['department'].queryset = Department.objects.filter(hospital=hospital)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('role') == DOCTOR and not cleaned.get('department'):
            self.add_error('department', "Department is required for the Doctor role.")
        return cleaned
