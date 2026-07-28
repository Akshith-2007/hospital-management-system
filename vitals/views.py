from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.roles import ATTENDER, role_required
from core.models import log_action
from hospitals.utils import get_staff_hospital
from visits.models import Visit

from .forms import VitalsForm
from .models import Vitals


@role_required(ATTENDER)
def search(request):
    hospital = get_staff_hospital(request.user)
    query = request.GET.get('q', '').strip()
    results = None
    if query:
        base = Visit.objects.filter(status='checked-in', hospital=hospital)
        results = base.filter(token_number__icontains=query) | base.filter(patient__full_name__icontains=query)
        results = results.select_related('patient', 'doctor__user').distinct().order_by('visit_date', 'token_number')[:30]
    return render(request, 'vitals/search.html', {'query': query, 'results': results})


@role_required(ATTENDER)
def entry(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    hospital = get_staff_hospital(request.user)
    if hospital is None or visit.hospital_id != hospital.id:
        raise PermissionDenied("This visit belongs to a different hospital.")
    if hasattr(visit, 'vitals'):
        messages.info(request, "Vitals were already recorded for this visit.")
        return redirect('vitals:search')

    if request.method == 'POST':
        form = VitalsForm(request.POST)
        if form.is_valid():
            vitals = form.save(commit=False)
            vitals.visit = visit
            vitals.recorded_by = request.user
            vitals.save()
            visit.status = 'vitals-done'
            visit.save(update_fields=['status', 'updated_at'])
            log_action(request.user, f"Recorded vitals for {visit.token_number}", vitals)
            messages.success(request, f"Vitals saved for token {visit.token_number}.")
            return redirect('vitals:search')
    else:
        form = VitalsForm()
    return render(request, 'vitals/entry.html', {'visit': visit, 'form': form})
