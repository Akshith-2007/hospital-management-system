def get_staff_hospital(user):
    """Resolve which hospital a staff user belongs to: a Doctor's hospital is
    derived via their department; everyone else (Attender/LabTech/Pharmacist/
    HospitalAdmin) via their StaffProfile. Returns None for patients, superusers,
    or anyone with no hospital link."""
    doctor_profile = getattr(user, 'doctor_profile', None)
    if doctor_profile is not None:
        return doctor_profile.department.hospital
    staff_profile = getattr(user, 'staff_profile', None)
    if staff_profile is not None:
        return staff_profile.hospital
    return None
