from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from core.roles import PHARMACIST, role_required
from core.models import log_action
from hospitals.utils import get_staff_hospital
from visits.models import Visit

from .forms import InventoryForm
from .models import DispenseRecord, Inventory


@role_required(PHARMACIST)
def dashboard(request):
    hospital = get_staff_hospital(request.user)
    query = request.GET.get('q', '').strip()
    visit = None
    if query:
        # Token numbers recur daily (per-department counters reset each day), so
        # without this ordering .first() would return the oldest same-numbered
        # visit instead of today's — order_by here overrides Visit's default
        # (oldest-first) ordering to prefer the most recent match.
        visit = Visit.objects.filter(token_number__iexact=query, hospital=hospital).order_by('-visit_date').first()
        if not visit:
            messages.error(request, f"No visit found for token '{query}'.")
        elif not hasattr(visit, 'prescription'):
            messages.info(request, "No prescription was written for this visit.")
    return render(request, 'pharmacy/dashboard.html', {'query': query, 'visit': visit})


@role_required(PHARMACIST)
def dispense(request, visit_id):
    visit = get_object_or_404(Visit, id=visit_id)
    hospital = get_staff_hospital(request.user)
    if hospital is None or visit.hospital_id != hospital.id:
        raise PermissionDenied("This visit belongs to a different hospital.")
    prescription = getattr(visit, 'prescription', None)
    if prescription is None:
        messages.error(request, "No prescription to dispense for this visit.")
        return redirect('pharmacy:dashboard')

    if hasattr(visit, 'dispense_record'):
        messages.info(request, "Already dispensed.")
        return redirect('pharmacy:dashboard')

    if request.method == 'POST':
        notes = request.POST.get('notes', '')
        for med in prescription.medicines.all():
            med.dispensed = True
            med.save(update_fields=['dispensed'])
            inv = Inventory.objects.filter(hospital=hospital, medicine_name__iexact=med.name).first()
            if inv and inv.stock_count > 0:
                inv.stock_count -= 1
                inv.save(update_fields=['stock_count'])
        DispenseRecord.objects.create(visit=visit, dispensed_by=request.user, notes=notes)
        visit.status = 'completed'
        visit.save(update_fields=['status', 'updated_at'])
        log_action(request.user, f"Dispensed medicines for {visit.token_number}", visit)
        messages.success(request, f"Medicines dispensed for {visit.token_number}. Visit completed.")
        return redirect('pharmacy:dashboard')

    return render(request, 'pharmacy/dispense.html', {'visit': visit, 'prescription': prescription})


@role_required(PHARMACIST)
def inventory_list(request):
    hospital = get_staff_hospital(request.user)
    items = Inventory.objects.filter(hospital=hospital)
    return render(request, 'pharmacy/inventory_list.html', {'items': items})


@role_required(PHARMACIST)
def inventory_create(request):
    hospital = get_staff_hospital(request.user)
    if request.method == 'POST':
        form = InventoryForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.hospital = hospital
            item.save()
            log_action(request.user, f"Added inventory item {item.medicine_name}", item)
            messages.success(request, f"Added {item.medicine_name} to inventory.")
            return redirect('pharmacy:inventory_list')
    else:
        form = InventoryForm()
    return render(request, 'pharmacy/inventory_form.html', {'form': form, 'title': 'Add Medicine'})


@role_required(PHARMACIST)
def inventory_edit(request, item_id):
    hospital = get_staff_hospital(request.user)
    item = get_object_or_404(Inventory, id=item_id, hospital=hospital)
    if request.method == 'POST':
        form = InventoryForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            log_action(request.user, f"Updated inventory item {item.medicine_name}", item)
            messages.success(request, f"Updated {item.medicine_name}.")
            return redirect('pharmacy:inventory_list')
    else:
        form = InventoryForm(instance=item)
    return render(request, 'pharmacy/inventory_form.html', {'form': form, 'title': f'Edit {item.medicine_name}'})
