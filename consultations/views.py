from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.roles import DOCTOR, role_required
from core.models import log_action
from visits.models import Visit

QUEUE_STATUSES = ['vitals-done', 'in-consultation', 'test-completed']


def _doctor_or_403(request):
    doctor = getattr(request.user, 'doctor_profile', None)
    if doctor is None and not request.user.is_superuser:
        raise PermissionDenied("No doctor profile linked to this account.")
    return doctor


@role_required(DOCTOR)
def dashboard(request):
    doctor = _doctor_or_403(request)
    today = timezone.localdate()
    queue = Visit.objects.filter(status__in=QUEUE_STATUSES, visit_date=today)
    if doctor is not None:
        queue = queue.filter(doctor=doctor)
    queue = queue.select_related('patient', 'slot').order_by('slot__start_time', 'token_number')
    return render(request, 'consultations/dashboard.html', {'queue': queue, 'today': today})


@role_required(DOCTOR)
def queue_json(request):
    doctor = _doctor_or_403(request)
    today = timezone.localdate()
    queue = Visit.objects.filter(status__in=QUEUE_STATUSES, visit_date=today)
    if doctor is not None:
        queue = queue.filter(doctor=doctor)
    queue = queue.select_related('patient').order_by('token_number')
    data = [
        {
            'id': v.id, 'token_number': v.token_number, 'patient': v.patient.full_name,
            'status': v.status, 'status_display': v.get_status_display(),
        }
        for v in queue
    ]
    return JsonResponse({'queue': data})


@role_required(DOCTOR)
def token_detail(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    doctor = _doctor_or_403(request)
    if doctor is not None and visit.doctor_id != doctor.id:
        raise PermissionDenied("This token is assigned to another doctor.")

    if request.method == 'POST':
        visit.diagnosis_notes = request.POST.get('diagnosis_notes', '')
        if visit.status == 'vitals-done':
            visit.status = 'in-consultation'
        visit.save(update_fields=['diagnosis_notes', 'status', 'updated_at'])
        log_action(request.user, f"Saved diagnosis notes for {visit.token_number}", visit)
        if request.POST.get('action') == 'complete':
            visit.status = 'completed'
            visit.save(update_fields=['status', 'updated_at'])
            log_action(request.user, f"Marked {visit.token_number} completed", visit)
            messages.success(request, f"Visit {visit.token_number} marked completed.")
            return redirect('consultations:dashboard')
        messages.success(request, "Notes saved.")
        return redirect('consultations:token_detail', visit_id=visit.id)

    if visit.status == 'vitals-done':
        visit.status = 'in-consultation'
        visit.save(update_fields=['status', 'updated_at'])

    patient = visit.patient
    history = patient.visits.exclude(id=visit.id).order_by('-visit_date')
    return render(request, 'consultations/token_detail.html', {
        'visit': visit, 'patient': patient, 'history': history,
    })


@role_required(DOCTOR)
def token_lookup(request):
    token = request.GET.get('token', '').strip()
    if token:
        # Token numbers recur daily (per-department counters reset each day), so
        # without this ordering .first() would return the oldest same-numbered
        # visit instead of today's — order_by here overrides Visit's default
        # (oldest-first) ordering to prefer the most recent match.
        visit = Visit.objects.filter(token_number__iexact=token).order_by('-visit_date').first()
        if visit:
            return redirect('consultations:token_detail', visit_id=visit.id)
        messages.error(request, f"No visit found for token '{token}'.")
    return redirect('consultations:dashboard')
