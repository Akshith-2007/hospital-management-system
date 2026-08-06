# Hospital App

A full-stack, **multi-tenant** hospital token-journey system — check-in → vitals →
doctor consultation → lab → pharmacy — built as a single Django project. See
[docs/hospital-app-build-prompt.md](docs/hospital-app-build-prompt.md) for the
original spec.

Runs entirely locally today (SQLite, local file storage, console email backend).
Moving to Azure SQL Database / Blob Storage / SendGrid later is a settings change only
(`hospital/settings.py`) — the application code doesn't need to change.

## Hierarchy

```
Super Admin (you)               — Django admin panel, sees every hospital
    └─ Hospital                 — a tenant on the platform, self-registers at /hospitals/register/
        └─ Hospital Admin       — manages only their own hospital's departments/doctors/staff
            ├─ Departments
            ├─ Doctors
            ├─ Attenders
            ├─ Lab Technicians
            └─ Pharmacists
```

Every hospital's data (departments, doctors, visits, prescriptions, lab orders,
inventory) is isolated from every other hospital — a staff member from one hospital
gets a 403 if they try to open another hospital's visit, even via a direct URL.
Patients don't have logins or accounts on the platform — they're checked in by an
attender (walk-in only, for now), who hands them their token number. Patient contact
details (name, phone, email) are captured at check-in so notifications can go out
without the patient ever needing to sign in anywhere.

## Setup

```powershell
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python manage.py migrate
.\venv\Scripts\python manage.py seed_demo_data
.\venv\Scripts\python manage.py runserver
```

Open http://127.0.0.1:8000/

## Demo logins

`seed_demo_data` creates **two** hospitals to demonstrate tenant isolation, plus a
platform super admin. Password for every account: **`Hospital@123`**

| Username         | Role | Hospital |
|-------------------|------|----------|
| admin             | Super Admin (Django admin, sees everything) | — platform-level |
| hospitaladmin1    | Hospital Admin | Demo Hospital |
| attender1         | Attender | Demo Hospital |
| doctor1           | Doctor (General Medicine) | Demo Hospital |
| doctor2           | Doctor (Cardiology) | Demo Hospital |
| labtech1          | Lab Technician | Demo Hospital |
| pharmacist1       | Pharmacist | Demo Hospital |
| hospitaladmin2    | Hospital Admin | City Care Hospital |
| attender2         | Attender | City Care Hospital |
| doctor3           | Doctor (Orthopedics) | City Care Hospital |
| labtech2          | Lab Technician | City Care Hospital |
| pharmacist2       | Pharmacist | City Care Hospital |

Patients don't log in. `seed_demo_data` also seeds one guest patient record
("Ramesh Kumar", no account) to search for when trying the walk-in check-in flow.

## Onboarding a new hospital

Anyone can self-register a hospital at **Register your Hospital** on the home page
(`/hospitals/register/`) — it creates the `Hospital` record and logs you straight
into a Hospital Admin dashboard where you add departments, then doctors/attenders/
labtechs/pharmacists (**Doctors & Staff → + Add Doctor / Staff**). Doctors get 3 days
of bookable slots auto-generated on creation; use **Generate next 3 days** on the
staff list to top up slots later.

## Walking through the full token journey

1. Log in as `attender1` → **Walk-in Check-in** → search for an existing patient
   (try "Ramesh") or **+ Add Patient** to register a new one on the spot → pick
   department → doctor → note the token number shown (e.g. `D1-001`) and hand it to
   the patient.
2. Still as `attender1` → **Vitals Entry** → search the token → enter vitals.
3. Log in as `doctor1` → **Queue** → open the token → save diagnosis notes → optionally
   **Order Lab Tests** and/or **Write Prescription** (generates a PDF).
4. If tests were ordered, have the attender record the patient's consent from the
   token detail page.
5. Log in as `labtech1` → **Lab Dashboard** → look up the token → enter results.
6. Log in as `pharmacist1` → **Pharmacy Dashboard** → look up the token → dispense.
7. Visit status is now `completed`.

Try the same journey logged in as the `*2` accounts (City Care Hospital) and confirm
Demo Hospital's staff can't see or open City Care's tokens, and vice versa.

## Running as a Windows service (always-on, no terminal window needed)

For day-to-day development, keep using `manage.py runserver` (auto-reload, full
error pages). To have the app run permanently in the background — starts with
Windows, keeps running after you log off — it's wrapped as a native Windows
service using `pywin32`, served by **Waitress** (a production-grade pure-Python
WSGI server; `runserver` explicitly isn't meant to be left running unattended).

Two files make this work, already in the repo:
- `serve_waitress.py` — serves the app with Waitress. Configurable via env vars
  `HOSPITAL_APP_HOST` (default `127.0.0.1`; set to `0.0.0.0` to allow other
  devices on your network to reach it) and `HOSPITAL_APP_PORT` (default `8000`).
- `winservice.py` — wraps `serve_waitress.py` as a Windows service named `HospitalApp`.

**Important: `pywin32` must be installed into your *system* Python, not (only)
the venv.** The Windows Service Control Manager launches `pythonservice.exe`,
which bootstraps `pywin32` itself before your app code ever runs — and it can
only reliably do that against a normal, registry-registered Python install, not
a virtualenv. (`winservice.py` still runs your actual app — Django, Waitress,
ReportLab — out of the venv; it adds the venv's `site-packages` to `sys.path`
itself. Only the pywin32/service-hosting layer needs to live in system Python.)

### Install steps (run these yourself — do this from an **Administrator
PowerShell**; registering a Windows service requires elevation, which an
assistant/automated session won't have)

```powershell
cd "path\to\Hospital App"

# One-time: app dependencies into the venv
.\venv\Scripts\pip install -r requirements.txt

# One-time: pywin32 into SYSTEM Python too, then its postinstall (elevated —
# this is what registers pythonservice.exe and copies its DLLs to System32)
python -m pip install pywin32
$postinstall = Join-Path (Split-Path (Get-Command python).Source) 'Scripts\pywin32_postinstall.py'
python $postinstall -install

# Install the service using SYSTEM Python (add --startup auto to start with Windows)
python winservice.py --startup auto install

# Start it
python winservice.py start

# Check it's up
Get-Service HospitalApp
```

Then open http://127.0.0.1:8000/ same as before.

### Managing it

```powershell
python winservice.py stop
python winservice.py restart
python winservice.py remove      # uninstall entirely
python winservice.py debug       # run in foreground to see errors live
```

You can also control it from `services.msc` (look for "Hospital App (Django +
Waitress)") once it's installed.

### Troubleshooting

- **Service won't start / exits immediately**: run `winservice.py debug` in a
  normal (non-service) console first — it runs the exact same code in the
  foreground and prints any traceback directly. Also check **Event Viewer →
  Windows Logs → Application**, source `HospitalApp` or `Python Service`, for
  logged errors.
- **"PythonService was unable to locate the service manager"** or
  **`ModuleNotFoundError: No module named 'servicemanager'`** in Event Viewer:
  pywin32 is missing (or only in the venv, not system Python) — see the
  "Important" note above. Re-run `python -m pip install pywin32` + its
  postinstall against **system** Python, then `winservice.py remove` and
  reinstall using system `python`, not `.\venv\Scripts\python`.
- **This project folder lives inside OneDrive.** By default the service runs as
  the `Local System` account, which can behave inconsistently with OneDrive's
  "Files On-Demand" placeholders (a file that looks present in Explorer isn't
  necessarily downloaded locally yet). If the service can't find `db.sqlite3` or
  crashes on startup, either:
  - Move the project to a plain local folder (e.g. `C:\HospitalApp`) outside any
    synced folder, and reinstall the service pointing at the new path, **or**
  - Reinstall the service to run as your own Windows account instead of Local
    System: `python winservice.py --username ".\<YourUsername>" --password <yourpassword> --startup auto install`
    (use `update` instead of `install` if it's already installed).
- **Changing the port**: edit `DEFAULT_PORT` in `serve_waitress.py` (or set
  `HOSPITAL_APP_PORT` as a **System** environment variable — Control Panel →
  System → Advanced → Environment Variables → System variables — then reboot;
  services.exe caches its environment at boot and generally won't pick up a
  changed *Machine*-level variable from just a service restart).

## Making it reachable on your LAN (other devices on your network)

By default (`serve_waitress.py`'s `DEFAULT_HOST = '0.0.0.0'`) the service
already binds to all network interfaces, not just `127.0.0.1` — so this is
mostly a firewall + IP-address exercise, not a code change. From an **elevated
PowerShell**:

```powershell
# 1. Allow inbound TCP 8000 (scoped to Private networks — i.e. trusted ones,
#    not any public Wi-Fi this machine might join)
New-NetFirewallRule -DisplayName "Hospital App" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private

# 2. Make sure the service is (re)started with the current code
python winservice.py restart

# 3. Find this machine's LAN IP to give to other devices
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | Select-Object InterfaceAlias, IPAddress
```

Then from any other device on the same Wi-Fi/network (phone, laptop, tablet),
browse to `http://<that-LAN-IP>:8000/`.

Notes:
- Your network connection needs to actually be set to the **Private** profile
  in Windows for that firewall rule to apply — check Settings → Network &
  Internet → Wi-Fi → your network → Network profile type.
- The LAN IP is usually DHCP-assigned and can change (e.g. after a router
  reboot) — re-run the `Get-NetIPAddress` command if it stops resolving, or set
  a DHCP reservation for this machine in your router.
- To restrict back to this machine only, change `DEFAULT_HOST` in
  `serve_waitress.py` back to `'127.0.0.1'` and `winservice.py restart`.
- There's no HTTPS and `DEBUG=True` here — fine for trusted devices on your own
  home network, but do **not** port-forward this through your router to the
  public internet as-is; that's a materially riskier step than LAN access.

## Setting this up on another computer

1. Copy/clone the project folder (ideally to a plain local path, not inside a
   cloud-sync folder — see the OneDrive note above).
2. Install Python 3.12+, then repeat the **Setup** steps above (`venv`, `pip
   install -r requirements.txt`, `migrate`, `seed_demo_data` if you want the demo
   data, `runserver` to sanity-check it works).
3. To also run it as a background service there, repeat the **Running as a
   Windows service** steps above (including the `pywin32_postinstall.py`
   step — it's per-machine, not something that carries over from copying files).

## Deploying for real: security hardening

Everything above (`DEBUG=True`, `ALLOWED_HOSTS=['*']`, no HTTPS) is fine for local
dev and LAN trials with test data, but **must** be tightened before real patient
data goes in. `hospital/settings.py` reads these from environment variables, so
hardening is a config change, not a code change:

| Env var | Local default | Set this for real deployment |
|---|---|---|
| `DJANGO_DEBUG` | `True` | `False` — `True` leaks stack traces, source paths, and settings to anyone who hits an error page |
| `DJANGO_SECRET_KEY` | a fixed insecure dev key | a unique random value, generated once, never committed — see below |
| `DJANGO_ALLOWED_HOSTS` | `*` (any host accepted) | comma-separated actual hostname(s)/IP, e.g. `192.168.1.50,hospitalpc` |
| `DJANGO_USE_HTTPS` | `False` | `True`, **only once HTTPS is actually in front of the app** — turning it on early breaks login (Secure cookies never get sent back over plain HTTP) |

Generate a real secret key once, on the deployment machine (don't reuse the one
below — this is just an example of the format):
```powershell
.\venv\Scripts\python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Set the four env vars above as **System** environment variables (Control Panel →
System → Advanced → Environment Variables) if running as the Windows service —
same reboot caveat as `HOSPITAL_APP_PORT` in the service section below.

**HTTPS** is the one that needs an infrastructure decision, since this is a LAN
deployment with no public domain. Options, roughly in order of setup effort:
1. **Tailscale** (free) — installs on the hospital PC and every device that needs
   access; gives the PC a private hostname with a real, trusted HTTPS certificate
   via MagicDNS, no port-forwarding or domain purchase needed.
2. **Reverse proxy with a self-signed cert** (Caddy or nginx in front of Waitress)
   — free, but every browser shows a one-time trust warning for the self-signed
   cert. If you go this way, uncomment `SECURE_PROXY_SSL_HEADER` in
   `hospital/settings.py` so Django trusts the proxy's HTTPS instead of redirect-
   looping.
3. Buy a domain + real cert (Let's Encrypt) — only makes sense if the app needs
   to be reachable outside the hospital's own network, which isn't the goal here.

One more thing worth raising with the hospital's own administration before going
live: real patient health data may fall under India's DPDP Act and whatever
clinical-data handling rules the hospital follows — that's a compliance sign-off,
not a technical one, and outside what this checklist covers.

## What's stubbed for local dev vs. the Azure-hosted target

- **Database**: SQLite (`db.sqlite3`). Swap `DATABASES` in `hospital/settings.py` for
  `mssql-django` + an Azure SQL connection string to move to the free serverless tier.
- **File storage**: local `media/` folder. Swap `DEFAULT_FILE_STORAGE` for
  `django-storages`' Azure Blob backend to persist uploads (lab result files,
  prescription PDFs) off the App Service filesystem.
- **Email**: console backend (emails are printed to the `runserver` log, not sent).
  Swap `EMAIL_BACKEND`/`EMAIL_HOST_*` for SendGrid SMTP settings.
- **WhatsApp**: no-op (messages are logged, not sent — see `notifications/whatsapp.py`).
  Set the `TWILIO_*` env vars described in `hospital/settings.py` to send for real.
- **PDF generation**: ReportLab (pure Python, no native dependencies) instead of
  WeasyPrint, which needs GTK/Pango system libraries that are painful to install on
  Windows.

None of these require application code changes — only `hospital/settings.py`.

## Patient notifications (email + WhatsApp)

Patients get a message on every channel they have on file (`accounts.Patient.email`
and `.phone`) at three points in the journey — check-in confirmation, prescription
ready, and lab result ready. The fan-out logic lives in
[`notifications/utils.py`](notifications/utils.py); email goes through Django's
`send_mail`, WhatsApp through [`notifications/whatsapp.py`](notifications/whatsapp.py)
(Twilio's WhatsApp API). Both are best-effort — a missing address/phone or a failed
send is logged and swallowed, never blocks the clinical workflow.

**Locally**, email prints to the `runserver` console (`EMAIL_BACKEND` = console
backend) and WhatsApp logs `[WhatsApp not configured] Would send to ...` instead of
sending, so you can see exactly what would go out without any account setup.

**To send real WhatsApp messages:**
1. Sign up at [twilio.com](https://www.twilio.com/) and activate the WhatsApp sandbox
   (Messaging → Try it out → Send a WhatsApp message) — or a production WhatsApp
   sender once your business is approved.
2. Set these as environment variables (never commit real values):
   - `TWILIO_ACCOUNT_SID`
   - `TWILIO_AUTH_TOKEN`
   - `TWILIO_WHATSAPP_FROM` — the sandbox/business number Twilio gives you, e.g.
     `+14155238886`
3. Sandbox only: each recipient must send the sandbox's join code to that number from
   their own WhatsApp once, before they can receive messages. Not needed with an
   approved production sender.

Patient phone numbers are stored as entered (`Patient.phone`); if a number doesn't
start with `+`, it's assumed local and prefixed with `WHATSAPP_DEFAULT_COUNTRY_CODE`
(defaults to `+91`) before sending.

**To send real email**, swap `EMAIL_BACKEND` for SMTP and set `EMAIL_HOST_*` /
`DEFAULT_FROM_EMAIL` — e.g. for SendGrid:
```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.sendgrid.net'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'apikey'
EMAIL_HOST_PASSWORD = os.environ.get('SENDGRID_API_KEY')
```
