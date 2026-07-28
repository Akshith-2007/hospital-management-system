"""Role/group name constants shared across apps, plus the role-check decorator."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ATTENDER = 'Attender'
DOCTOR = 'Doctor'
LAB_TECH = 'LabTech'
PHARMACIST = 'Pharmacist'
HOSPITAL_ADMIN = 'HospitalAdmin'
ADMIN = 'Admin'  # platform super admin — driven by is_superuser, not group membership
PATIENT = 'Patient'

ALL_STAFF_ROLES = [ATTENDER, DOCTOR, LAB_TECH, PHARMACIST, HOSPITAL_ADMIN]


def user_in_group(user, group_name):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name=group_name).exists()


def role_required(*group_names):
    """View decorator: require login AND membership in one of the given groups
    (or superuser). Raises PermissionDenied (403) otherwise."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if request.user.is_superuser or any(
                request.user.groups.filter(name=g).exists() for g in group_names
            ):
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("You do not have access to this page.")

        return _wrapped

    return decorator


def primary_role(user):
    """Best-guess single role for a user, used for post-login redirect and nav."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN
    for role in ALL_STAFF_ROLES:
        if user.groups.filter(name=role).exists():
            return role
    if hasattr(user, 'patient_profile'):
        return PATIENT
    return None
