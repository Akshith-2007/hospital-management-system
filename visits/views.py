from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.forms import PatientQuickForm
from accounts.models import Patient
from core.roles import ATTENDER, role_required
from core.models import log_action
from doctors.models import Department, Doctor, DoctorSlot
from hospitals.models import Hospital
from hospitals.utils import get_staff_hospital
from notifications.utils import notify_token_confirmation

from .models import Visit


# ---------- Online check-in (patient) ----------

@login_required
def online_checkin(request):
    patient = getattr(request.user, 'patient_profile', None)
    if patient is None:
        messages.error(request, "Only patients can check in online.")
        return redirect('core:home')

    hospitals = Hospital.objects.filter(is_active=True)
    hospital_id = request.GET.get('hospital')
    department_id = request.GET.get('department')
    doctor_id = request.GET.get('doctor')
    departments = Department.objects.filter(hospital_id=hospital_id) if hospital_id else Department.objects.none()
    doctors = Doctor.objects.filter(department_id=department_id) if department_id else Doctor.objects.none()
    slots = []
    if doctor_id:
        today = timezone.localdate()
        slots = DoctorSlot.objects.filter(
            doctor_id=doctor_id, date__gte=today, is_booked=False
        ).order_by('date', 'start_time')[:30]

    if request.method == 'POST':
        slot_id = request.POST.get('slot')
        slot = get_object_or_404(DoctorSlot, id=slot_id)
        with transaction.atomic():
            slot = DoctorSlot.objects.select_for_update().get(id=slot.id)
            if slot.is_booked:
                messages.error(request, "That slot was just booked by someone else. Please pick another.")
                return redirect(
                    f"{request.path}?hospital={slot.doctor.department.hospital_id}"
                    f"&department={slot.doctor.department_id}&doctor={slot.doctor_id}"
                )
            department = slot.doctor.department
            token = Visit.generate_token(department, slot.date)
            visit = Visit.objects.create(
                hospital=department.hospital, patient=patient, doctor=slot.doctor, department=department,
                slot=slot, visit_date=slot.date, token_number=token,
                status='checked-in', source='online',
            )
            slot.is_booked = True
            slot.save(update_fields=['is_booked'])
        notify_token_confirmation(patient, visit)
        log_action(request.user, f"Checked in online, token {token}", visit)
        messages.success(request, f"Checked in! Your token is {token}.")
        return redirect('visits:token_confirmation', visit_id=visit.id)

    return render(request, 'visits/online_checkin.html', {
        'hospitals': hospitals,
        'departments': departments,
        'doctors': doctors,
        'slots': slots,
        'selected_hospital': int(hospital_id) if hospital_id else None,
        'selected_department': int(department_id) if department_id else None,
        'selected_doctor': int(doctor_id) if doctor_id else None,
    })


@login_required
def token_confirmation(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    patient = getattr(request.user, 'patient_profile', None)
    is_owner_patient = patient is not None and visit.patient_id == patient.id
    hospital = get_staff_hospital(request.user)
    is_same_hospital_staff = hospital is not None and hospital.id == visit.hospital_id
    if not (is_owner_patient or request.user.is_superuser or is_same_hospital_staff):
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
