import datetime

from django.utils import timezone

from .models import DoctorSlot


def generate_daily_slots(doctor, days=3, start=datetime.time(9, 0), end=datetime.time(17, 0), duration_minutes=20):
    """Create bookable slots for a doctor from today through `days` days ahead.
    Idempotent — safe to call repeatedly (existing slots are left untouched)."""
    today = timezone.localdate()
    created = 0
    for day_offset in range(days):
        date = today + datetime.timedelta(days=day_offset)
        current = datetime.datetime.combine(date, start)
        end_dt = datetime.datetime.combine(date, end)
        while current < end_dt:
            slot_start = current.time()
            slot_end = (current + datetime.timedelta(minutes=duration_minutes)).time()
            _, was_created = DoctorSlot.objects.get_or_create(
                doctor=doctor, date=date, start_time=slot_start,
                defaults={'end_time': slot_end},
            )
            if was_created:
                created += 1
            current += datetime.timedelta(minutes=duration_minutes)
    return created
