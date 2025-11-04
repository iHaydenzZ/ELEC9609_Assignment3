# Dental Appointment Scheduling System

> **Course:** ELEC3609/9609 – Internet Software Platforms
> **Group:** Thu 13-16 _06
> **Team Members:**
>
> - **Yichen Luo** 
> - **Xitong Zeng** 
> - **Xin Zhang** 
> - **Li Yang** 
> **Note:** Earlier commits were made under a different email(3236560971yl@gmail.com) before university LDAP synchronization.
Verified contributions are now recorded under the university account **lyan0201@uni.sydney.edu.au**.

---

## MVP Overview
- The **Dental Appointment Scheduling System** is a full-stack web application built with **Django (MVT)** and **React.js**, designed to provide a **conflict-free, real-time appointment platform** for patients and doctors.

  ### Objectives

  - Enable **patients** to easily find dentists, view available time slots, and book appointments within 60 seconds.
  - Allow **doctors** to manage weekly availability and view their daily schedules.
  - Prevent **double-booking conflicts** and enforce **2-hour cancellation policies**.
  - Improve scheduling efficiency and user satisfaction in small-to-medium clinics.

---



## Database Setup and Structure

This project uses **PostgreSQL 15** with a database named **`clinic_management`** and schema **`medical_appointment`**.
The schema has been refactored in **Phase 1** to support multi-clinic doctors and advanced appointment tracking.

###  Database Refactoring Summary

- **Removed:** legacy `admin` table (admins now live in `accounts_user` with `role='Admin'`).
- **Added:** `doctor_clinics` (many-to-many junction between doctors and clinics).
- **Added:** appointment cancellation tracking fields
   (`cancelled_at`, `cancelled_by_id`, `cancellation_reason`, `updated_at`).
- **Removed:** `clinics.doctor_id` (replaced by many-to-many relationship).

###  macOS

1. **Install PostgreSQL 15**

   ```bash
   brew install postgresql@15
   brew services start postgresql@15
   ```

2. **Create or reset the database**

   ```bash
   export PGPASSWORD=postgres
   dropdb -h localhost -p 5432 -U postgres clinic_management || true
   createdb -h localhost -p 5432 -U postgres clinic_management
   ```

3. **Initialize schema**

   ```bash
   psql -h localhost -p 5432 -U postgres -d clinic_management -f docs/db/init.sql
   ```

4. **Run migrations and load sample data**

   ```bash
   source .venv/bin/activate
   python manage.py migrate
   python manage.py populate_sample_data
   ```

### Windows 

1. **Install PostgreSQL 15**

   ```powershell
   choco install postgresql15 -y
   $env:Path += ";C:\Program Files\PostgreSQL\15\bin"
   ```

2. **Create or reset the database**

   ```powershell
   $env:PGPASSWORD = 'postgres'
   dropdb   -h localhost -p 5432 -U postgres clinic_management 2>$null
   createdb -h localhost -p 5432 -U postgres clinic_management
   ```

3. **Initialize schema**

   ```powershell
   psql -h localhost -p 5432 -U postgres -d clinic_management -f "docs\db\init.sql"
   ```

4. **Run migrations and load sample data**

   ```powershell
   .venv\Scripts\Activate.ps1
   python manage.py migrate
   python manage.py populate_sample_data
   ```

### Database Structure

| Table                  | Purpose                      | Notes                           |
| ---------------------- | ---------------------------- | ------------------------------- |
| **accounts_user**      | Authentication for all roles | includes Admin, Doctor, Patient |
| **clinics**            | Clinic details               | 3 sample records                |
| **doctor**             | Doctor profiles              | 3 sample records                |
| **patient**            | Patient profiles             | 5 sample records                |
| **specialty**          | Medical specialties          | 5 sample records                |
| **doctor_clinics**     | Doctor–Clinic link (M:M)     | 6 relationships                 |
| **doctor_specialties** | Doctor–Specialty link (M:M)  | 5 relationships                 |
| **appointments**       | Appointment data             | includes cancellation tracking  |
| **availabilities**     | Doctor available slots       | updated by triggers             |



## Frontend Startup Guide

- New `frontend/` directory contains a React 18 + MUI single-page app scaffolded per assignment guide.
- Uses axios with session-based auth and CSRF headers aligned to the Django backend JSON format.
- Key routes: patient and doctor dashboards via React Router + context-based auth guard.
- Install deps with `npm install` inside `frontend/`, start dev server via `npm start` (expects backend at `http://localhost:8000`).

### **Setup**

Following the command line in /frontend

**install:**

```
npm install
```

**deploy:**

```
npm start
```

**visit:**

```url
http://localhost:3000/login
```

**To avoid cross-origin issue:**

we added proxy in `frontend/package.json`

```json
"proxy": "http://127.0.0.1:8000"
```

**environment file added:**

```properties
REACT_APP_API_BASE_URL=/api
REACT_APP_POLLING_INTERVAL=30000
REACT_APP_SESSION_TIMEOUT=1800000
```

------



## Backend Startup Guide

This document covers everything needed to boot the Django backend for the Dental Appointment Scheduling System on macOS and Windows. The backend targets **Python 3.11+** and **PostgreSQL 15** with a database named `clinic_management` and the schema `medical_appointment` (enforced via `config/settings/dev.py`).

- Default settings: `config/settings/__init__.py` imports `dev`, so no extra `DJANGO_SETTINGS_MODULE` export is required for local work.
- Unified JSON responses: success `{ "ok": true, "data": {} }`, failure `{ "ok": false, "error": { "code", "message" } }`.
- Health check and auth sanity endpoints live under `/api` (see `docs/api.md` for the full contract).

---

### Quick Start (all platforms)

1. Ensure PostgreSQL is running locally and the `clinic_management` database + `medical_appointment` schema exist (`docs/db/init.sql` sets this up).
2. Create/activate a Python virtual environment.
3. `pip install -r requirements.txt`
4. `python manage.py migrate`
5. (Optional) `python manage.py populate_sample_data`
6. `python manage.py runserver`
7. Hit `http://127.0.0.1:8000/api/ping` to confirm the backend is serving requests.

---

### macOS 

> Replace `pip` with `pip3` if your system defaults to Python 2.x.

**1. Install prerequisites**

```bash
brew install postgresql@15
brew services start postgresql@15
python3 --version
pip3 --version
```

**2. Create/reset the database**

```bash
export PGPASSWORD=postgres
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>/dev/null || true
createdb -h localhost -p 5432 -U postgres clinic_management
psql -h localhost -p 5432 -U postgres -d clinic_management -f docs/db/init.sql
```

The SQL script ensures the `medical_appointment` schema exists and is set as the default search_path so that Django migrations target the correct schema.

**3. Prepare the Python environment**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**4. Run migrations and seed sample data**

```bash
python manage.py migrate
python manage.py populate_sample_data   # optional but gives usable accounts & clinics
```

Sample logins (from `readme_database.md`):

- Admin `admin@clinic.com / Admin123!@#`
- Doctor `dr.smith@clinic.com / Doctor123!@#`
- Patient `john.doe@example.com / Patient123!@#`

**5. Launch the development server**

```bash
python manage.py runserver 0.0.0.0:8000
```

**6. Smoke-test the API**

```bash
curl http://127.0.0.1:8000/api/ping
curl http://127.0.0.1:8000/api/dentists
```

Both endpoints should return `{ "ok": true, ... }` payloads.

---

### Windows 

> Run PowerShell as a regular user unless you are installing system packages; admin rights are only required for Chocolatey or the PostgreSQL installer.

**1. Install prerequisites**

```powershell
# Option A: installer from postgresql.org
# Option B: Chocolatey (admin shell)
choco install postgresql15 -y
$env:Path += ";C:\Program Files\PostgreSQL\15\bin"

python --version   # or py --version
pip --version
```

**2. Create/reset the database**

```powershell
$env:PGPASSWORD = 'postgres'
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>$null
createdb -h localhost -p 5432 -U postgres clinic_management
psql -h localhost -p 5432 -U postgres -d clinic_management -f "docs\db\init.sql"
```

**3. Prepare the Python environment**

```powershell
py -3.11 -m venv .venv          # adjust version if needed
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**4. Run migrations and optional seed data**

```powershell
python manage.py migrate
python manage.py populate_sample_data
```

**5. Launch the development server**

```powershell
python manage.py runserver
```

**6. Smoke-test the API**

```powershell
Invoke-WebRequest http://127.0.0.1:8000/api/ping | Select-Object -ExpandProperty Content
Invoke-WebRequest http://127.0.0.1:8000/api/dentists | Select-Object -ExpandProperty Content
```

---

## Deployment Checklist

> Use these steps before copying artefacts to AWS. Paths assume the project root on your workstation.

1. **Environment file**  
   - Copy `.env.prod.example` to `.env.prod` and fill `SECRET_KEY`, database credentials, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`.  
   - Keep `.env.prod` outside version control; you will upload its contents to `/etc/clinic-platform.env` on the EC2 instance.

2. **Python dependencies**  
   - Ensure your virtualenv contains `uwsgi` by running `pip install -r requirements.txt`.  
   - Run `python manage.py check --deploy --settings=config.settings.prod` to catch missing prod settings early.

3. **Build artefacts**  
   - Frontend: `cd frontend && npm install && npm run build` (outputs to `frontend/build/`).  
   - Copy `frontend/.env.production.example` to `frontend/.env.production` and adjust values before building if you need non-default API URLs.  
   - Backend static assets: `python manage.py collectstatic --noinput --settings=config.settings.prod` (writes to `staticfiles/`).

4. **Review deployment templates**  
   - `deploy/uwsgi.ini`: confirm paths (`chdir`, sockets, user/group) match your target directories.  
   - `deploy/uwsgi.service`: update `User`, `EnvironmentFile`, and `ExecStart` paths before copying into `/etc/systemd/system/`.  
   - `deploy/nginx.conf.sample`: adjust SSL certificate paths; point `alias` directives to your static, media, and React build directories.

5. **Server preparation (run on EC2)**  
   - Create application directories: `/srv/clinic-platform`, `/srv/clinic-platform/staticfiles`, `/srv/clinic-platform/media`, `/var/www/frontend`.  
   - Create the environment file at `/etc/clinic-platform.env` with variables from `.env.prod`.  
   - Install system packages: `python3-venv`, `nginx`, `postgresql`, `certbot` (or `openssl` for self-signed), `uwsgi-plugin-python3`.  
   - Enable `ufw` (allow 22, 80, 443) and configure SSH for key-only access.

6. **Service enablement**  
   - Copy and enable the systemd unit: `sudo systemctl enable --now uwsgi-clinic`.  
   - Test nginx configuration (`sudo nginx -t`) then reload.  
   - Reboot the instance once to ensure nginx and uWSGI start automatically.

7. **Validation**  
   - Visit `https://<public-ip>/` and `/app/` to confirm the Django API and React SPA load correctly.  
   - Run a basic load test (e.g., `hey -n 50 -c 5 https://<public-ip>/api/ping`) to demonstrate the 5-concurrent-user requirement.  
   - Capture screenshots/log excerpts for the Assignment 3 report (SSL status, `systemctl status`, firewall rules, `psql` access).

Keep the templates in `deploy/` up to date with any future infrastructure tweaks; they form the evidence that you’re not relying on Django’s development server in production.

### Environment Variables & Configuration

- Database overrides (optional): `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Defaults match the commands above (`clinic_management / postgres / postgres / localhost / 5432`).
- `DATABASES["default"]["OPTIONS"]["options"] = "-c search_path=medical_appointment"` so your PostgreSQL role must be allowed to create/read objects in that schema.
- Tests: `DJANGO_SETTINGS_MODULE=config.settings.test` (see `config/settings/test.py`).
- Static files & templates are configured in `config/settings/base.py`; no manual steps required for local dev.

---

### Useful Django Commands

```bash
python manage.py createsuperuser       # add admin accounts
python manage.py db_selftest           # insert & verify representative DB records
python manage.py db_selftest --cleanup # remove the records created by the self-test
python manage.py shell_plus            # (if django-extensions installed) inspect data
python manage.py showmigrations        # confirm migration status
```

Windows users can run the same commands after activating `.venv\Scripts\Activate.ps1`.



## **Test Work flow **

### **Windows**

- **Activate virtual environment:** 

  ```powershell
  # switch to local root path
  cd E:\USYD\class\ELEC3609 Internet Software Platforms\project\code
  ```

  If you have virtual environment, switch to it:

  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```

- **Install test dependencies:** 

  ```powershell
  pip install coverage pyotp
  ```

- **Configure Django for tests:** In PowerShell run 

  ```powershell
  $env:DJANGO_SETTINGS_MODULE = 'config.settings.test'
  ```

- **Execute test suite with coverage:** 

  ```powershell
  coverage run manage.py test
  ```

- **Inspect coverage summary:** 

  ```powershell
  coverage report -m
  ```

- **`Optional` HTML coverage report:** 

  ```
  coverage html then open htmlcov\index.html
  ```

- **Deactivate virtual environment when finished:** 

  ```
  deactivate
  ```



### **MacOS**

- **Activate virtual environment:**

  ```
  # switch to local project root path
  cd ~/USYD/class/ELEC3609\ Internet\ Software\ Platforms/project/code
  ```

  If you already have a virtual environment, activate it:

  ```
  source .venv/bin/activate
  ```

- **Install test dependencies:**

  ```
  pip install coverage pyotp
  ```

- **Configure Django for tests:**
   Set the environment variable for test configuration:

  ```
  export DJANGO_SETTINGS_MODULE=config.settings.test
  ```

- **Execute test suite with coverage:**

  ```
  coverage run manage.py test
  ```

- **Inspect coverage summary:**

  ```
  coverage report -m
  ```

- **(Optional) Generate HTML coverage report:**

  ```
  coverage html && open htmlcov/index.html
  ```

- **Deactivate virtual environment when finished:**

  ```
  deactivate
  ```

------



## **API Documentation**

The backend provides a REST-style API designed for the **Dental Appointment Scheduling System**, exposing resources for authentication, doctor self-service, patient booking, and administrative management.

All responses follow a unified JSON envelope format:

```json
# Success
{ "ok": true, "data": { ... }, "meta": { ... } }

# Error
{ "ok": false, "error": { "code": "...", "message": "..." } }
```

### **Base URL**

```url
http://127.0.0.1:8000/api
```

### **Core Endpoint Categories**

| Category             | Description                                                  | Example Endpoints                                            |
| -------------------- | ------------------------------------------------------------ | ------------------------------------------------------------ |
| **Health Check**     | Verify service availability                                  | `GET /api/ping`                                              |
| **Authentication**   | User registration, login/logout, session validation          | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me` |
| **Doctor Portal**    | Manage doctor profiles, create availabilities, view schedules | `/api/doctors/me`, `/api/availability`, `/api/appointments/doctor-schedule` |
| **Patient Booking**  | Browse and book available slots, view or cancel appointments | `/api/appointments/available-summary`, `/api/appointments`, `/api/appointments/my`, `/api/appointments/{id}/cancel` |
| **Clinic Directory** | Retrieve clinic information                                  | `/api/clinics`                                               |
| **Admin Panel**      | Manage users, doctors, patients, and appointments            | `/api/admin/doctors`, `/api/admin/users`, `/api/admin/appointments` |



### **Full Reference**

For detailed request/response examples, payload schemas, and pagination rules, please refer to the full API specification:

Project Path: **readme_api.md**

GitHub Link: [readme_api](https://github.sydney.edu.au/2025S2-INTERNET-SOFTWARE-PLATFORM/Thu-13-16-06/blob/main/readme_api.md)

------



## Known Issues & Planned Improvements

1. **Dentist discovery endpoints are placeholders.** `GET /api/dentists`, `GET /api/dentists/{id}`, and the related slot feed still return empty scaffolding (`clinics/views.py:11-34`). Frontend callers currently see no real-time availability until these routes are wired to `DoctorMA`/`AvailabilityMA`. _Planned fix:_ hydrate responses from the medical_appointment schema (or new managed models) so search, detail, and slot data reflect real clinicians.

2. **Legacy schema dependency causes brittle setup.** Several admin and scheduling views query unmanaged tables inside the `medical_appointment` schema. If `docs/db/init.sql` is skipped or the schema name changes, endpoints fall back to empty data or raise `ProgrammingError: relation ... does not exist` (`accounts/views.py:214-353`, `appointments/views.py:937-1046`). _Planned fix:_ either ship migrations that create the same tables in Django or add runtime feature flags to short-circuit those features until the schema is provisioned.

3. **User data can drift between Django and legacy tables.** Admin user edits attempt to mirror emails/roles into `doctor`, `patient`, and `admin` tables via raw SQL (`accounts/views.py:702-761`), but failures are silently ignored. That means profile changes may not reach the scheduling schema, breaking downstream joins. _Planned fix:_ move clinicians/patients fully into Django models and expose management commands to re-sync legacy data during the transition period.

4. **Doctor-side tooling lacks validation feedback in UI.** Availability creation, schedule views, and cancellation flows rely on raw SQL errors for edge cases (e.g., overlapping slots, clinic assignments). The React dashboard does not yet surface those errors, so doctors only see toast failures without actionable guidance. _Planned fix:_ expose structured error codes/messages in the frontend and add pre-flight validation (clinic assignments, slot collisions) before submitting mutations.
