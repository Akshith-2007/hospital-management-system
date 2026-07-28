from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.models import Group, User
from django.shortcuts import get_object_or_404, redirect, render

from core.models import log_action
from core.roles import DOCTOR, HOSPITAL_ADMIN, role_required
from doctors.models import Department, Doctor
from doctors.services import generate_daily_slots

from .forms import DepartmentForm, HospitalRegistrationForm, StaffCreateForm
from .models import StaffProfile
from .utils import get_staff_hospital


def register_hospital(request):
    if request.user.is_authenticated:
        return redirect('accounts:post_login_redirect')
    if request.method == 'POST':
        form = HospitalRegistrationForm(request.POST)
        if form.is_valid():
            user, hospital = form.save()
            login(request, user)
            Group.objects.get_or_create(name=HOSPITAL_ADMIN)
            user.groups.add(Group.objects.get(name=HOSPITAL_ADMIN))
            messages.success(request, f"{hospital.name} is registered — welcome!")
            return redirect('accounts:post_login_redirect')
        messages.error(request, "Could not register your hospital — please fix the errors below.")
    else:
        form = HospitalRegistrationForm()
    return render(request, 'hospitals/register.html', {'form': form})


@role_required(HOSPITAL_ADMIN)
def admin_dashboard(request):
    hospital = get_staff_hospital(request.user)
    context = {
        'hospital': hospital,
        'department_count': Department.objects.filter(hospital=hospital).count(),
        'doctor_count': Doctor.objects.filter(department__hospital=hospital).count(),
        'staff_count': StaffProfile.objects.filter(hospital=hospital).count(),
    }
    return render(request, 'hospitals/admin_dashboard.html', context)


@role_required(HOSPITAL_ADMIN)
def department_list(request):
    hospital = get_staff_hospital(request.user)
    departments = Department.objects.filter(hospital=hospital)
    return render(request, 'hospitals/department_list.html', {'departments': departments})


@role_required(HOSPITAL_ADMIN)
def department_create(request):
    hospital = get_staff_hospital(request.user)
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            dept = form.save(commit=False)
            dept.hospital = hospital
            dept.save()
            log_action(request.user, f"Created department {dept.name}", dept)
            messages.success(request, f"Department '{dept.name}' created.")
            return redirect('hospitals:department_list')
    else:
        form = DepartmentForm()
    return render(request, 'hospitals/department_form.html', {'form': form, 'title': 'Add Department'})


@role_required(HOSPITAL_ADMIN)
def department_edit(request, department_id):
    hospital = get_staff_hospital(request.user)
    dept = get_object_or_404(Department, id=department_id, hospital=hospital)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=dept)
        if form.is_valid():
            form.save()
            messages.success(request, f"Department '{dept.name}' updated.")
            return redirect('hospitals:department_list')
    else:
        form = DepartmentForm(instance=dept)
    return render(request, 'hospitals/department_form.html', {'form': form, 'title': f'Edit {dept.name}'})


@role_required(HOSPITAL_ADMIN)
def staff_list(request):
    hospital = get_staff_hospital(request.user)
    doctors = Doctor.objects.filter(department__hospital=hospital).select_related('user', 'department')
    staff = StaffProfile.objects.filter(hospital=hospital).select_related('user')
    return render(request, 'hospitals/staff_list.html', {'doctors': doctors, 'staff': staff})


@role_required(HOSPITAL_ADMIN)
def staff_create(request):
    hospital = get_staff_hospital(request.user)
    if request.method == 'POST':
        form = StaffCreateForm(request.POST, hospital=hospital)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data.get('first_name', '')
            user.last_name = form.cleaned_data.get('last_name', '')
            user.save()
            role = form.cleaned_data['role']
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)

            if role == DOCTOR:
                doctor = Doctor.objects.create(
                    user=user, department=form.cleaned_data['department'],
                    specialization=form.cleaned_data.get('specialization', ''),
                    phone=form.cleaned_data.get('phone', ''),
                )
                generate_daily_slots(doctor)
            else:
                StaffProfile.objects.create(user=user, hospital=hospital)

            log_action(request.user, f"Added {role} staff member {user.username}", user)
            messages.success(request, f"{user.username} added as {role}.")
            return redirect('hospitals:staff_list')
    else:
        form = StaffCreateForm(hospital=hospital)
    return render(request, 'hospitals/staff_form.html', {'form': form})


@role_required(HOSPITAL_ADMIN)
def doctor_generate_slots(request, doctor_id):
    hospital = get_staff_hospital(request.user)
    doctor = get_object_or_404(Doctor, id=doctor_id, department__hospital=hospital)
    if request.method == 'POST':
        created = generate_daily_slots(doctor)
        messages.success(request, f"Generated {created} new slot(s) for {doctor}.")
    return redirect('hospitals:staff_list')
