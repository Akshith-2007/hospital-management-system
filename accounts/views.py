from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from core.roles import ADMIN, ATTENDER, DOCTOR, HOSPITAL_ADMIN, LAB_TECH, PATIENT, PHARMACIST, primary_role

from .forms import PatientRegistrationForm


def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:post_login_redirect')
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Account created — welcome, {user.patient_profile.full_name}!")
            return redirect('accounts:post_login_redirect')
        messages.error(request, "Could not create your account — please fix the errors below.")
    else:
        form = PatientRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


ROLE_REDIRECTS = {
    ATTENDER: 'visits:walkin_checkin',
    DOCTOR: 'consultations:dashboard',
    LAB_TECH: 'lab:dashboard',
    PHARMACIST: 'pharmacy:dashboard',
    HOSPITAL_ADMIN: 'hospitals:admin_dashboard',
    ADMIN: 'admin:index',
    PATIENT: 'accounts:patient_dashboard',
}


@login_required
def post_login_redirect(request):
    role = primary_role(request.user)
    url_name = ROLE_REDIRECTS.get(role, 'core:home')
    return redirect(url_name)


@login_required
def patient_dashboard(request):
    patient = getattr(request.user, 'patient_profile', None)
    if patient is None:
        return redirect('core:home')
    visits = patient.visits.select_related('doctor__user', 'department').order_by('-visit_date', '-id')
    return render(request, 'accounts/patient_dashboard.html', {'patient': patient, 'visits': visits})
