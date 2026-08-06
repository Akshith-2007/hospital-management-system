"""
Django settings for hospital project.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Falls back to a fixed local-dev key so `runserver`/tests work out of the box;
# set the DJANGO_SECRET_KEY env var to a unique random value (never commit it)
# for any real deployment — see README "Deploying for real: security hardening".
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-ym$-0@1x%z@u42$$7ow_$alvmopfj_gjs0g*e1)ezir4%#w96@',
)

# Defaults to on so local `runserver` shows full error pages out of the box.
# MUST be turned off for any real deployment (env var DJANGO_DEBUG=False) —
# left on, it leaks stack traces, source file paths, and settings values to
# anyone who triggers an error page.
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

# Wide open by default for local dev / LAN trials. For a real deployment, set
# DJANGO_ALLOWED_HOSTS to a comma-separated list of the actual hostname(s)/IP
# the app is served on, e.g. "192.168.1.50,hospitalpc" — otherwise Django will
# accept a request claiming to be any host at all.
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

# HTTPS-dependent hardening. Off by default because turning these on without
# HTTPS actually in front of the app breaks it (cookies marked Secure never
# get sent back over plain HTTP -> permanent "please log in" loop). Once
# HTTPS is in place (reverse proxy, Tailscale, etc.), set DJANGO_USE_HTTPS=True.
USE_HTTPS = os.environ.get('DJANGO_USE_HTTPS', 'False') == 'True'
SESSION_COOKIE_SECURE = USE_HTTPS
CSRF_COOKIE_SECURE = USE_HTTPS
SECURE_SSL_REDIRECT = USE_HTTPS

# Only needed if a reverse proxy (nginx/Caddy) terminates TLS and forwards
# plain HTTP to Waitress — uncomment so Django trusts the proxy's header
# instead of seeing every request as HTTP and redirect-looping. Not needed if
# nothing sits in front of Waitress.
# SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'core',
    'hospitals',
    'accounts',
    'doctors',
    'visits',
    'vitals',
    'consultations',
    'prescriptions',
    'lab',
    'pharmacy',
    'notifications',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'hospital.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.user_role',
            ],
        },
    },
]

WSGI_APPLICATION = 'hospital.wsgi.application'


# Database
# Local dev uses SQLite. To move to Azure SQL Database later, swap this block
# for the mssql-django engine + connection string via environment variables —
# no application code changes are required since only the Django ORM is used.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True


STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Local file storage now; swap DEFAULT_FILE_STORAGE for django-storages'
# Azure backend later to move uploads (lab result files, prescription PDFs)
# to Blob Storage without touching application code.
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:post_login_redirect'
LOGOUT_REDIRECT_URL = 'accounts:login'

# Console backend for local dev — prints emails to the runserver log instead
# of sending them. Swap for SendGrid SMTP settings (via env vars) in production.
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'Hospital App <no-reply@hospital.local>'

# WhatsApp notifications via Twilio's WhatsApp API. Leave these unset for local
# dev — notifications/whatsapp.py just logs the message instead of sending it
# (same idea as the console email backend above). To send for real:
#   1. Sign up at twilio.com, activate the WhatsApp sandbox (or a production
#      WhatsApp sender once approved) under Messaging → Try it out → WhatsApp.
#   2. Set these three as environment variables (never commit real values):
#      TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM (the
#      sandbox/business number Twilio gives you, e.g. +14155238886).
#   3. Each recipient must first send the sandbox's join code to that number
#      from their own WhatsApp (one-time, sandbox only — not needed once you
#      have an approved production sender).
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
TWILIO_WHATSAPP_FROM = os.environ.get('TWILIO_WHATSAPP_FROM', '')
# Prepended to patient phone numbers that weren't entered in +<countrycode>
# international format, so WhatsApp/Twilio can address them.
WHATSAPP_DEFAULT_COUNTRY_CODE = os.environ.get('WHATSAPP_DEFAULT_COUNTRY_CODE', '+91')
