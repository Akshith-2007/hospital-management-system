from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from core.roles import ADMIN, ATTENDER, DOCTOR, HOSPITAL_ADMIN, LAB_TECH, PHARMACIST, primary_role

ROLE_REDIRECTS = {
    ATTENDER: 'visits:walkin_checkin',
    DOCTOR: 'consultations:dashboard',
    LAB_TECH: 'lab:dashboard',
    PHARMACIST: 'pharmacy:dashboard',
    HOSPITAL_ADMIN: 'hospitals:admin_dashboard',
    ADMIN: 'admin:index',
}


@login_required
def post_login_redirect(request):
    role = primary_role(request.user)
    url_name = ROLE_REDIRECTS.get(role, 'core:home')
    return redirect(url_name)
