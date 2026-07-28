from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from accounts.models import Patient
from core.roles import ATTENDER, DOCTOR, HOSPITAL_ADMIN, LAB_TECH, PHARMACIST
from doctors.models import Department, Doctor
from doctors.services import generate_daily_slots
from hospitals.models import Hospital, StaffProfile
from pharmacy.models import Inventory

DEMO_PASSWORD = 'Hospital@123'

DEFAULT_INVENTORY = [
    ('Paracetamol 500mg', 200), ('Amoxicillin 250mg', 150),
    ('Cetirizine 10mg', 100), ('Atorvastatin 10mg', 80),
]


class Command(BaseCommand):
    help = "Seed two demo hospitals (tenants), one login per role in each, plus a platform super admin."

    def handle(self, *args, **options):
        for role in [ATTENDER, DOCTOR, LAB_TECH, PHARMACIST, HOSPITAL_ADMIN]:
            Group.objects.get_or_create(name=role)

        admin_user, created = User.objects.get_or_create(
            username='admin', defaults={'email': 'admin@hospital.local', 'is_staff': True, 'is_superuser': True}
        )
        if created:
            admin_user.set_password(DEMO_PASSWORD)
            admin_user.save()

        self._seed_hospital(
            hospital_name='Demo Hospital',
            hospital_admin_username='hospitaladmin1',
            departments=[
                ('General Medicine', 'General checkups and consultations.'),
                ('Cardiology', 'Heart and cardiovascular care.'),
            ],
            doctors=[
                ('doctor1', 'Asha', 'Rao', 'General Medicine', 'General Physician'),
                ('doctor2', 'Vikram', 'Shah', 'Cardiology', 'Cardiologist'),
            ],
            attender_username='attender1', labtech_username='labtech1', pharmacist_username='pharmacist1',
        )

        self._seed_hospital(
            hospital_name='City Care Hospital',
            hospital_admin_username='hospitaladmin2',
            departments=[
                ('Orthopedics', 'Bone and joint care.'),
            ],
            doctors=[
                ('doctor3', 'Meera', 'Iyer', 'Orthopedics', 'Orthopedic Surgeon'),
            ],
            attender_username='attender2', labtech_username='labtech2', pharmacist_username='pharmacist2',
        )

        patient_user, created = User.objects.get_or_create(
            username='patient1', defaults={'email': 'patient1@hospital.local'}
        )
        if created:
            patient_user.set_password(DEMO_PASSWORD)
            patient_user.save()
        Patient.objects.get_or_create(
            user=patient_user,
            defaults={
                'full_name': 'Ramesh Kumar', 'email': 'patient1@hospital.local',
                'phone': '9876500001', 'gender': 'M', 'blood_group': 'O+',
            },
        )

        self.stdout.write(self.style.SUCCESS('Demo data seeded. Login credentials (username / password):'))
        for u in [
            'admin', 'hospitaladmin1', 'attender1', 'doctor1', 'doctor2', 'labtech1', 'pharmacist1',
            'hospitaladmin2', 'attender2', 'doctor3', 'labtech2', 'pharmacist2', 'patient1',
        ]:
            self.stdout.write(f'  {u} / {DEMO_PASSWORD}')

    def _seed_hospital(self, hospital_name, hospital_admin_username, departments, doctors,
                        attender_username, labtech_username, pharmacist_username):
        hospital, _ = Hospital.objects.get_or_create(name=hospital_name)

        dept_objs = {}
        for name, description in departments:
            dept, _ = Department.objects.get_or_create(
                hospital=hospital, name=name, defaults={'description': description}
            )
            dept_objs[name] = dept

        self._make_staff_user(hospital_admin_username, HOSPITAL_ADMIN, hospital)
        self._make_staff_user(attender_username, ATTENDER, hospital)
        self._make_staff_user(labtech_username, LAB_TECH, hospital)
        self._make_staff_user(pharmacist_username, PHARMACIST, hospital)

        for username, first_name, last_name, dept_name, specialization in doctors:
            doctor_user = self._make_staff_user(username, DOCTOR, hospital=None, first_name=first_name, last_name=last_name)
            doctor, _ = Doctor.objects.get_or_create(
                user=doctor_user, defaults={'department': dept_objs[dept_name], 'specialization': specialization}
            )
            generate_daily_slots(doctor)

        for name, stock in DEFAULT_INVENTORY:
            Inventory.objects.get_or_create(hospital=hospital, medicine_name=name, defaults={'stock_count': stock})

    def _make_staff_user(self, username, role, hospital, first_name='', last_name=''):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': f'{username}@hospital.local', 'first_name': first_name, 'last_name': last_name},
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        group = Group.objects.get(name=role)
        user.groups.add(group)
        if hospital is not None:
            StaffProfile.objects.get_or_create(user=user, defaults={'hospital': hospital})
        return user
