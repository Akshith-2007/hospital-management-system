from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from core.roles import DOCTOR, role_required
from core.models import log_action
from hospitals.utils import get_staff_hospital
from notifications.utils import notify_prescription_ready
from visits.models import Visit

from .forms import MedicineFormSet, PrescriptionForm
from .models import Prescription
from .pdf import build_prescription_pdf


@role_required(DOCTOR)
def create_or_edit(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    doctor = getattr(request.user, 'doctor_profile', None)
    if doctor is not None and visit.doctor_id != doctor.id:
        raise PermissionDenied("This token is assigned to another doctor.")

    prescription, _ = Prescription.objects.get_or_create(
        visit=visit, defaults={'doctor': doctor or visit.doctor}
    )

    if request.method == 'POST':
        form = PrescriptionForm(request.POST, instance=prescription)
        formset = MedicineFormSet(request.POST, instance=prescription)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            build_prescription_pdf(prescription)
            notify_prescription_ready(visit.patient, visit)
            log_action(request.user, f"Saved prescription for {visit.token_number}", prescription)
            messages.success(request, "Prescription saved and PDF generated.")
            return redirect('consultations:token_detail', visit_id=visit.id)
    else:
        form = PrescriptionForm(instance=prescription)
        formset = MedicineFormSet(instance=prescription)

    return render(request, 'prescriptions/create.html', {
        'visit': visit, 'form': form, 'formset': formset,
    })


@login_required
def pdf_view(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    prescription = getattr(visit, 'prescription', None)
    if prescription is None or not prescription.pdf_file:
        raise Http404("No prescription PDF available for this visit.")

    patient = getattr(request.user, 'patient_profile', None)
    is_owner_patient = patient is not None and visit.patient_id == patient.id
    hospital = get_staff_hospital(request.user)
    is_same_hospital_staff = hospital is not None and hospital.id == visit.hospital_id
    if not (is_owner_patient or request.user.is_superuser or is_same_hospital_staff):
        raise PermissionDenied("You do not have access to this prescription.")

    return FileResponse(prescription.pdf_file.open('rb'), content_type='application/pdf',
                         filename=prescription.pdf_file.name.split('/')[-1])
