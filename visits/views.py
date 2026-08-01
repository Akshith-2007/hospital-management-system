from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.forms import PatientQuickForm
from accounts.models import Patient
from core.roles import ATTENDER, role_required
from core.models import log_action
from doctors.models import Department, Doctor
from hospitals.utils import get_staff_hospital
from notifications.utils import notify_token_confirmation

from .models import Visit


@login_required
def token_confirmation(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    hospital = get_staff_hospital(request.user)
    is_same_hospital_staff = hospital is not None and hospital.id == visit.hospital_id
    if not (request.user.is_superuser or is_same_hospital_staff):
        messages.error(request, "You do not have access to this visit.")
        return redirect('core:home')
    queue_ahead = Visit.objects.filter(
        department=visit.department, visit_date=visit.visit_date, doctor=visit.doctor,
        status__in=['checked-in', 'vitals-done'], token_number__lt=visit.token_number,
    ).count()
    return render(request, 'visits/token_confirmation.html', {'visit': visit, 'queue_ahead': queue_ahead})


# ---------- Walk-in check-in (attender) ----------

@role_required(ATTENDER)
def walkin_checkin(request):
    query = request.GET.get('q', '').strip()
    results = None
    if query:
        results = Patient.objects.filter(full_name__icontains=query) | Patient.objects.filter(phone__icontains=query)
        results = results.distinct()[:20]
    return render(request, 'visits/walkin_search.html', {'query': query, 'results': results})


@role_required(ATTENDER)
def walkin_new_patient(request):
    if request.method == 'POST':
        form = PatientQuickForm(request.POST)
        if form.is_valid():
            patient = form.save()
            log_action(request.user, f"Registered walk-in patient {patient.full_name}", patient)
            return redirect('visits:walkin_select_doctor', patient_id=patient.id)
    else:
        form = PatientQuickForm()
    return render(request, 'visits/walkin_new_patient.html', {'form': form})


@role_required(ATTENDER)
def walkin_select_doctor(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    hospital = get_staff_hospital(request.user)
    departments = Department.objects.filter(hospital=hospital)
    department_id = request.GET.get('department') or request.POST.get('department')
    doctors = Doctor.objects.filter(department_id=department_id, department__hospital=hospital) if department_id else Doctor.objects.none()

    if request.method == 'POST' and request.POST.get('doctor'):
        doctor = get_object_or_404(Doctor, id=request.POST['doctor'], department__hospital=hospital)
        today = timezone.localdate()
        token = Visit.generate_token(doctor.department, today)
        visit = Visit.objects.create(
            hospital=hospital, patient=patient, doctor=doctor, department=doctor.department,
            visit_date=today, token_number=token, status='checked-in',
            source='walk-in', checked_in_by=request.user,
        )
        notify_token_confirmation(patient, visit)
        log_action(request.user, f"Walk-in check-in, token {token}", visit)
        messages.success(request, f"Token {token} generated for {patient.full_name}.")
        return redirect('visits:token_confirmation', visit_id=visit.id)

    return render(request, 'visits/walkin_select_doctor.html', {
        'patient': patient, 'departments': departments, 'doctors': doctors,
        'selected_department': int(department_id) if department_id else None,
    })
