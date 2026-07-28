from django import forms

from doctors.models import Department, Doctor


class DepartmentDoctorForm(forms.Form):
    """Used for walk-in check-in: attender picks department then doctor (no slot)."""
    department = forms.ModelChoiceField(queryset=Department.objects.all())
    doctor = forms.ModelChoiceField(queryset=Doctor.objects.none())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        department_id = None
        if self.data.get('department'):
            department_id = self.data.get('department')
        elif self.initial.get('department'):
            department_id = self.initial.get('department')
        if department_id:
            self.fields['doctor'].queryset = Doctor.objects.filter(department_id=department_id)
