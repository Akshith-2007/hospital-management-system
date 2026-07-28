import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_notification_email(to_email, subject, message):
    """Best-effort email send — logs and swallows failures so a broken/missing
    email address never blocks the clinical workflow (check-in, prescriptions)."""
    if not to_email:
        return
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=False)
    except Exception:
        logger.exception("Failed to send email to %s", to_email)


def notify_token_confirmation(patient, visit):
    if not patient.email:
        return
    send_notification_email(
        patient.email,
        f"Your token: {visit.token_number}",
        (
            f"Dear {patient.full_name},\n\n"
            f"Your check-in is confirmed.\n"
            f"Token number: {visit.token_number}\n"
            f"Doctor: {visit.doctor}\n"
            f"Department: {visit.department}\n"
            f"Date: {visit.visit_date}\n"
            + (f"Slot: {visit.slot.start_time.strftime('%H:%M')}\n" if visit.slot else "")
            + "\nPlease arrive a few minutes early.\n"
        ),
    )


def notify_prescription_ready(patient, visit):
    if not patient.email:
        return
    send_notification_email(
        patient.email,
        f"Prescription ready — token {visit.token_number}",
        (
            f"Dear {patient.full_name},\n\n"
            f"Your prescription for visit {visit.token_number} is ready. "
            f"You can view/download it from your patient portal.\n"
        ),
    )
