from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from core.roles import DOCTOR, LAB_TECH, role_required
from core.models import log_action
from hospitals.utils import get_staff_hospital
from notifications.utils import notify_lab_result_ready
from visits.models import Visit

from .forms import LabOrderForm, LabResultForm
from .models import LabOrder, LabTestItem


@role_required(DOCTOR)
def order_tests(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    doctor = getattr(request.user, 'doctor_profile', None)
    if doctor is not None and visit.doctor_id != doctor.id:
        raise PermissionDenied("This token is assigned to another doctor.")
    if hasattr(visit, 'lab_order'):
        messages.info(request, "Tests were already ordered for this visit.")
        return redirect('consultations:token_detail', visit_id=visit.id)

    if request.method == 'POST':
        form = LabOrderForm(request.POST)
        if form.is_valid():
            lines = [line.strip() for line in form.cleaned_data['tests'].splitlines() if line.strip()]
            if not lines:
                messages.error(request, "Enter at least one test.")
            else:
                order = LabOrder.objects.create(visit=visit, ordered_by=doctor or visit.doctor)
                LabTestItem.objects.bulk_create([LabTestItem(lab_order=order, test_name=t) for t in lines])
                visit.status = 'test-pending'
                visit.save(update_fields=['status', 'updated_at'])
                log_action(request.user, f"Ordered lab tests for {visit.token_number}", order)
                messages.success(request, "Tests ordered. Awaiting patient consent.")
                return redirect('consultations:token_detail', visit_id=visit.id)
    else:
        form = LabOrderForm()
    return render(request, 'lab/order_tests.html', {'visit': visit, 'form': form})


def _can_manage_consent(request, visit):
    """The platform superuser, or a staff member of the SAME hospital as this
    visit — never staff from another hospital. Patients don't log in, so
    consent is always recorded by staff on the patient's behalf."""
    if request.user.is_superuser:
        return True
    hospital = get_staff_hospital(request.user)
    return hospital is not None and hospital.id == visit.hospital_id


@login_required
def consent(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    order = get_object_or_404(LabOrder, visit=visit)
    if not _can_manage_consent(request, visit):
        raise PermissionDenied("You do not have access to this lab order.")

    if request.method == 'POST':
        decision = request.POST.get('decision')
        if decision == 'yes':
            order.patient_consent = True
            order.status = 'ordered'
            messages.success(request, "Consent recorded. Tests forwarded to the lab.")
        else:
            order.patient_consent = False
            order.status = 'declined'
            visit.status = 'completed'
            visit.save(update_fields=['status', 'updated_at'])
            messages.info(request, "Tests declined.")
        order.save(update_fields=['patient_consent', 'status'])
        log_action(request.user, f"Recorded lab consent={order.patient_consent} for {visit.token_number}", order)
        return redirect('accounts:post_login_redirect')

    return render(request, 'lab/consent.html', {'visit': visit, 'order': order})


@role_required(LAB_TECH)
def dashboard(request):
    hospital = get_staff_hospital(request.user)
    query = request.GET.get('q', '').strip()
    order = None
    if query:
        # Token numbers recur daily (per-department counters reset each day), so
        # without this ordering .first() would return the oldest same-numbered
        # visit instead of today's — order_by here overrides Visit's default
        # (oldest-first) ordering to prefer the most recent match.
        visit = Visit.objects.filter(token_number__iexact=query, hospital=hospital).order_by('-visit_date').first()
        if visit and hasattr(visit, 'lab_order'):
            order = visit.lab_order
        else:
            messages.error(request, f"No lab order found for token '{query}'.")
    pending = LabOrder.objects.filter(
        status='ordered', visit__hospital=hospital
    ).select_related('visit__patient').order_by('visit__visit_date')
    return render(request, 'lab/dashboard.html', {'query': query, 'order': order, 'pending': pending})


@role_required(LAB_TECH)
def result_entry(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    hospital = get_staff_hospital(request.user)
    if hospital is None or visit.hospital_id != hospital.id:
        raise PermissionDenied("This visit belongs to a different hospital.")
    order = get_object_or_404(LabOrder, visit=visit)
    if order.status not in ('ordered', 'in-progress'):
        messages.error(request, "This lab order is not awaiting results (check patient consent).")
        return redirect('lab:dashboard')

    if request.method == 'POST':
        form = LabResultForm(request.POST, request.FILES)
        if form.is_valid():
            result = form.save(commit=False)
            result.lab_order = order
            result.uploaded_by = request.user
            result.save()
            order.status = 'completed'
            order.save(update_fields=['status'])
            visit.status = 'test-completed'
            visit.save(update_fields=['status', 'updated_at'])
            log_action(request.user, f"Uploaded lab result for {visit.token_number}", result)
            notify_lab_result_ready(visit.patient, visit)
            messages.success(request, f"Result saved for {visit.token_number}.")
            return redirect('lab:dashboard')
    else:
        form = LabResultForm()
    return render(request, 'lab/result_entry.html', {'visit': visit, 'order': order, 'form': form})


@login_required
def view_result(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    order = get_object_or_404(LabOrder, visit=visit)
    result = getattr(order, 'result', None)
    if not _can_manage_consent(request, visit):
        raise PermissionDenied("You do not have access to this lab result.")
    if result is None:
        raise Http404("No result uploaded yet.")
    return render(request, 'lab/view_result.html', {'visit': visit, 'order': order, 'result': result})


@login_required
def download_result_file(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    order = get_object_or_404(LabOrder, visit=visit)
    result = getattr(order, 'result', None)
    if not _can_manage_consent(request, visit):
        raise PermissionDenied("You do not have access to this file.")
    if result is None or not result.result_file:
        raise Http404("No file available.")
    return FileResponse(result.result_file.open('rb'), filename=result.result_file.name.split('/')[-1])
