import base64
import logging
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


def _to_whatsapp_address(phone):
    phone = (phone or '').strip()
    if not phone:
        return None
    if not phone.startswith('+'):
        phone = settings.WHATSAPP_DEFAULT_COUNTRY_CODE + phone.lstrip('0')
    return f"whatsapp:{phone}"


def send_whatsapp_message(to_phone, message):
    """Best-effort WhatsApp send via Twilio's REST API — logs and swallows
    failures so a broken/missing phone number never blocks the clinical
    workflow (check-in, prescriptions, lab results). No-ops (just logs) when
    Twilio credentials aren't configured, same as the console email backend
    does for local dev."""
    to = _to_whatsapp_address(to_phone)
    if not to:
        return
    if not (settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_WHATSAPP_FROM):
        logger.warning("[WhatsApp not configured] Would send to %s: %s", to, message)
        return

    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    data = urllib.parse.urlencode({
        'From': f"whatsapp:{settings.TWILIO_WHATSAPP_FROM}",
        'To': to,
        'Body': message,
    }).encode()
    auth = base64.b64encode(f"{settings.TWILIO_ACCOUNT_SID}:{settings.TWILIO_AUTH_TOKEN}".encode()).decode()
    request = urllib.request.Request(url, data=data, headers={
        'Authorization': f'Basic {auth}',
        'Content-Type': 'application/x-www-form-urlencoded',
    })
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            response.read()
    except Exception:
        logger.exception("Failed to send WhatsApp message to %s", to)
