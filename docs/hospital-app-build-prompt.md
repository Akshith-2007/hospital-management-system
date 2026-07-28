# Hospital Management System — Build Prompt

## Project Overview
Build a full-stack hospital management web application that digitizes the complete
patient journey — from check-in to consultation to lab testing to pharmacy —
using a single shared **token number** as the thread that connects every stage.
The system must store all patient records persistently and make them instantly
retrievable by token number at every station (reception, doctor, lab, pharmacy).

---

## User Roles

1. **Patient** — registers, checks in (online or walk-in), receives token, views/downloads prescription
2. **Attender / Receptionist** — records vitals, manages walk-ins, verifies patient identity
3. **Doctor** — views patient record, consults, prescribes, orders tests
4. **Lab Technician** — receives test orders, uploads results
5. **Pharmacist** — receives prescriptions, dispenses medicines
6. **Admin** — manages users, doctors' schedules, departments, reports

---

## Core Workflow (build in this order)

### 1. Patient Check-In
- Two entry paths:
  - **Online check-in**: patient logs in (or enters basic details as guest), selects
    department/doctor, and picks a **flexible time slot** from the doctor's available
    slots for the day.
  - **Walk-in check-in**: attender/receptionist registers the patient at the desk.
- On check-in (either path), system auto-generates a **unique token number**
  (e.g., `D3-014` = Dept 3, token 14) tied to:
  - Patient ID
  - Doctor ID
  - Date
  - Assigned/estimated time slot
  - Status (`checked-in`, `vitals-done`, `in-consultation`, `completed`)
- Token + estimated wait time is shown to the patient (and optionally sent via SMS/email).

### 2. Vitals Entry (Attender)
- Attender searches by token number or patient name.
- Enters: BP, temperature, pulse, weight, height, SpO2, and any other required vitals,
  plus a free-text field for presenting symptoms/complaints.
- This data is saved against that patient's record **and that specific visit/token**,
  not just the patient profile — history must be visit-wise.
- Status updates to `vitals-done`, patient enters doctor's queue.

### 3. Doctor Consultation
- Doctor's dashboard shows the **live queue** of tokens for the day, ordered by slot/status.
- Doctor enters/selects a token number and instantly sees:
  - Current visit vitals + symptoms (from step 2)
  - Full patient history: past visits, past prescriptions, past lab reports, chronic
    conditions/allergies if recorded
- Doctor records diagnosis notes, writes a **prescription** (medicine name, dosage,
  frequency, duration, instructions), and optionally orders **lab tests**.
- On completion:
  - Prescription is generated as both a **printable hard copy** (PDF for printer)
    and a **soft copy** (downloadable/emailable PDF, viewable in patient portal).
  - If tests were ordered, the patient is prompted: *"Doctor has recommended the
    following tests. Do you want to proceed?"* — only on patient consent does the
    order get forwarded to the lab queue.

### 4. Lab Workflow
- Lab technician dashboard: enter token number → see the exact tests ordered for
  that patient (only if patient consented).
- Lab tech uploads results (values, files/PDFs, or scanned reports) against that
  visit record.
- Results become instantly visible to the doctor and in the patient's history for
  future visits.
- Status: `test-pending` → `test-completed`.

### 5. Pharmacy Workflow
- Pharmacist dashboard: enter token number → see the prescription for that visit.
- Pharmacist marks medicines as dispensed (optionally deduct from inventory if you
  want stock management).
- Patient visit marked `completed` once pharmacy step is done (or made optional if
  patient wants to buy medicines elsewhere).

---

## Data to Store (Patient Record Structure)

Design the database so a **visit** is its own record linked to a **patient**, not
merged into one flat profile. Suggested core entities:

- `patients` — id, name, DOB, gender, contact, address, blood group, allergies, chronic conditions
- `visits` — id, patient_id, doctor_id, department, date, time_slot, token_number, status
- `vitals` — visit_id, bp, temp, pulse, weight, height, spo2, symptoms, recorded_by, timestamp
- `prescriptions` — visit_id, doctor_id, medicines[] (name, dosage, frequency, duration, instructions), notes
- `lab_orders` — visit_id, tests[], patient_consent (bool), status
- `lab_results` — lab_order_id, result_data/file, uploaded_by, timestamp
- `pharmacy_dispense` — visit_id, medicines_given[], dispensed_by, timestamp
- `users` — id, role, name, credentials (for staff login)
- `doctors` — id, name, department, available_slots, schedule

This structure means: at any point, pulling up a `patient_id` returns their entire
visit history, and pulling up a `token_number` returns everything about that one visit.

---

## Non-Functional Requirements
- **Security**: role-based access control (a lab tech shouldn't see billing, a
  pharmacist shouldn't edit vitals); encrypt sensitive data; secure authentication
  for staff and patients.
- **Audit trail**: log who entered/edited what and when (important for medical records).
- **Real-time updates**: queue status and token progress should update live for
  patients waiting and staff dashboards (WebSockets or polling).
- **Notifications**: Email for token confirmation, queue position, and prescription-ready
  alerts (SMS is a later stretch goal, not part of the free-tier MVP).
- **PDF generation**: for prescriptions and lab reports (printable + downloadable).
- **Responsive design**: reception/doctor/lab/pharmacy dashboards on desktop; patient
  check-in should work well on mobile too.
- **Scalability**: should handle multiple departments, multiple doctors in parallel,
  concurrent token generation without collisions.

---

## Tech Stack (locked in — Python-only, deployed on Azure free tier)

This must be built as a **single Python codebase** (no separate Node/React frontend)
so it deploys as one Azure App Service resource, entirely within Azure's always-free
tier limits.

- **Framework**: Django — use its built-in auth system for role-based login
  (patient/attender/doctor/lab/pharmacist/admin), its ORM for the schema below, its
  admin panel for the Admin role, and Django templates (or Django REST Framework if
  a decoupled API is preferred) for the dashboards.
- **Hosting**: Azure App Service (Linux, Python), **F1 free tier**. Django is
  auto-detected by App Service with no extra config needed.
- **Database**: Azure SQL Database, **free serverless tier** (100K vCore-seconds/month,
  32GB storage, always free). Connect via `mssql-django` / `pyodbc`. Important: never
  click "continue using database for additional charges" when the free monthly
  allowance runs out — that switches you to paid billing for the rest of the month.
- **Auth**: Django's built-in authentication + permissions/groups for role-based
  access control — no third-party auth service needed.
- **PDF generation**: WeasyPrint or ReportLab (pure Python) for prescriptions and
  lab reports, both hard-copy printable and downloadable soft copy.
- **File storage**: Azure Blob Storage, **free 5GB tier**, for uploaded lab reports
  and generated PDFs — don't rely on App Service's local filesystem, since it isn't
  guaranteed persistent across restarts on the free tier.
- **Real-time queue updates**: use simple polling (an endpoint the frontend calls
  every few seconds) rather than WebSockets — WebSocket support (Django Channels) is
  unreliable on the free F1 App Service tier.
- **Email notifications**: Django's email backend + SendGrid free tier (~100
  emails/day) for token confirmations and "prescription ready" alerts. (Skip SMS —
  there's no genuinely free SMS option on Azure; add it later only if budget allows.)
- **Cost safety net**: set up an Azure budget alert (e.g., Cost Management → Budgets)
  from day one, since Azure does not auto-cap spending once free limits are exceeded,
  and free tiers must be actively selected — they aren't the default when creating
  a resource.

---

## Build Instructions for the AI Coding Assistant
Build this as a single Django project, in phases, so it stays testable at each step:
1. Set up the Django project, connect to Azure SQL Database (free tier), define the
   models (entities above), and set up Django auth + groups/permissions for each role.
2. Build patient check-in (online + walk-in) with token generation logic.
3. Build the attender's vitals-entry view.
4. Build the doctor's dashboard (live queue, token lookup, full patient history view,
   prescription writer, test-order form).
5. Build the lab technician's dashboard (token lookup, test list, result upload to
   Azure Blob Storage).
6. Build the pharmacist's dashboard (token lookup, prescription view, dispense action).
7. Add PDF generation (WeasyPrint/ReportLab) for prescriptions — hard copy + soft copy.
8. Add email notifications (Django email backend + SendGrid free tier) for token
   confirmation and prescription-ready alerts.
9. Build the admin panel (Django admin, extended as needed) for managing doctors,
   schedules, and departments.
10. Add polling-based live queue updates, tidy up templates/UI, add error handling,
    and test the full token journey end-to-end.
11. Deploy to Azure App Service (Linux, Python, F1 free tier), connect Azure SQL and
    Blob Storage, and set an Azure budget alert before going live.
