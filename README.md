# Dental Appointment Scheduling System

> Built with **Django (MVT)**. Goal: conflict-free appointments, clear availability management, Patient–Doctor workflow.  
> Course: ELEC3609/9609 — Assignment 2 (Django required)  
> Due: 2025-10-22 11:59 PM (Week 11)

---

## MVP Overview
- Accounts & roles: **Patient / Doctor**
- Doctor search & details, bookable slots (placeholders ready)
- Appointment create / double-booking prevention / reschedule & cancel policy (≤2h locked)
- History, rating, messaging (later)
- Custom **user-facing dashboard** (non–Django Admin)

---

## Yichen (Owner A: Backend & MVT) — Completed
**Matches rubric: MVT, modular routing, exception handling, split settings (dev/prod), static/media setup**

- **MVT skeleton**: `accounts/ clinics/ appointments/ dashboard/ common/`
- **Modular routing**: root `config/urls.py` only `include`s each app’s `urls.py`
- **Unified response & exceptions**: `common/responses.py (ok/err)`, `common/exceptions.py`, `common/middleware.py`
- **Split settings**: `config/settings/{base,dev,prod}.py` (and `settings/__init__.py` defaults to `dev`)
- **Static/Media**: `STATIC_*`, `MEDIA_*` configured; `templates/` ready
- **Entrypoints**: `config/wsgi.py`, `config/asgi.py`
- **Custom user**: `accounts.User(AbstractUser)` + `role` (`PATIENT` / `DOCTOR`) with migrations
- **Endpoints (AJAX-ready placeholders / minimal auth implemented)**
  - `GET /api/ping` (health; also issues CSRF)
  - `GET /api/dentists` (empty list + paging shape)
  - `GET /api/appointments/my` (empty list + paging shape)
  - `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
  - `GET /dashboard/` (user dashboard placeholder)
- **API Contract**: `docs/api.md` (v0.1 template for team alignment)

> Bonus (recommended): add **Password Validators** and minimal **LOGGING** in `config/settings/base.py`.

---

### Appendix: Auth (minimal backend) — Quick Notes
- **Session-based login** (Django Session + CSRF), not JWT
- **Password complexity** via `AUTH_PASSWORD_VALIDATORS` (len≥8, no common/number-only, avoid similarity)
- **Unified response**: success `{ ok:true, data:{...} }`; failure `{ ok:false, error:{ code, message } }`
- **Endpoints (Base URL `/api`)**
  | Method | Path                | Purpose                     | JSON Example                  |
  |-------:|---------------------|-----------------------------|-------------------------------|
  | GET    | `/api/ping`         | Health & issue CSRF cookie  | —                             |
  | POST   | `/api/auth/register`| Register                    | `{ "name":"Alice","email":"a@a.com","password":"Abcd1234!" }` |
  | POST   | `/api/auth/login`   | Login (session)             | `{ "email":"a@a.com","password":"Abcd1234!" }` |
  | POST   | `/api/auth/logout`  | Logout                      | `{}`                          |
  | GET    | `/api/auth/me`      | Current user                | —                             |

**Success example**
```json
{ "ok": true, "data": { "id": 1, "username": "a@a.com", "email": "a@a.com", "role": "PATIENT" } }

```
### Backend Authentication & Infrastructure Tests (Completed)

#### What we finished

- **CSRF flow fixed**  
  - Updated `base.py` → `CSRF_COOKIE_HTTPONLY = False`  
  - Now frontend JS can read `csrftoken`, so no more `403 CSRF verification failed`.

- **Register API checked**  
  - Registered a new user with a random email (`bob${Date.now()}@test.com`).  
  - Got the correct JSON format `{ok: true, data: {...}}`, data saved in DB.  
  - When trying the same email again, it returned `{ok: false, error:{ code:'CONFLICT' }}`, which is the expected behavior.

- **Login API checked**  
  - Logged in with the new account.  
  - Session created successfully, `/api/auth/me` returned correct user info: `id, username, email, role`.  
  - Matches the format defined in the README appendix.

- **Logout API checked**  
  - Called `/api/auth/logout` → session cleared.  
  - Accessing `/api/auth/me` again returned 401 (not logged in).  

- **Full round-trip works**  
  - Register → Login → Me → Logout → Me again.  
  - Everything works end-to-end: session handling, CSRF check, and unified JSON responses are now stable.  
  - This matches the “minimal Auth implementation” in the README.


###  Directory Layout & Responsibilities
```text
dental_app/
├─ manage.py
├─ docs/
│  └─ api.md                  # API contract (v0.1) for the team
├─ config/
│  ├─ urls.py                 # Root router: only include app-level urls (modular)
│  ├─ wsgi.py / asgi.py       # Entrypoints
│  └─ settings/
│     ├─ base.py              # Common settings (apps/middleware/static/media/templates)
│     ├─ dev.py               # Dev (DEBUG=True, console email backend)
│     ├─ prod.py              # Prod placeholder (demonstrates split)
│     └─ __init__.py          # default: from .dev import *
├─ common/                    # Cross-cutting backend layer
│  ├─ responses.py            # ok()/err() unified JSON
│  ├─ exceptions.py           # DomainError + error codes
│  ├─ middleware.py           # Exception→JSON, session idle timeout
│  ├─ http.py                 # Paging & param parsing (consistent list APIs)
│  ├─ policies.py             # RESCHEDULE_WINDOW_HOURS = 2 (single source of truth)
│  └─ auth.py                 # Decorators: @require_role("DOCTOR"/"PATIENT"), @require_auth
├─ accounts/                  # Account domain
│  ├─ models.py               # User(AbstractUser) + role
│  ├─ urls.py                 # /api/ping, /api/auth/
│  └─ views.py                # ping + auth endpoints (minimal)
├─ clinics/                   # Doctors/clinics/availability (placeholders)
│  ├─ urls.py                 # /api/dentists, /{id}, /{id}/slots
│  └─ views.py
├─ appointments/              # Appointments domain (placeholders)
│  ├─ urls.py                 # /api/appointments, /api/appointments/my
│  └─ views.py
├─ dashboard/                 # User-facing dashboard (non-Admin)
│  ├─ urls.py                 # /dashboard/
│  └─ views.py
├─ templates/                 # Templates (base.html, error pages)
│  ├─ 404.html                # Friendly 404
│  ├─ 500.html                # Friendly 500
│  ├─ daash_doctor.html       
│  ├─ daash_patient.html       
│  └─ base.html               # Base template
└─ static/                    # CSS/JS maintained by frontend

```

## Xin Zhang (B. Database & Security — Completed)

### Database Setup (PostgreSQL)
- **Database Engine**: PostgreSQL 15 (replaces SQLite)
- **Database Name**: `clinic_management`
- **Configuration**: Updated `config/settings/base.py` to use PostgreSQL with environment variable support
- **Dependencies**: Added `psycopg2-binary>=2.9.0` to `requirements.txt`

### Models Implementation (Completed)
- **`accounts/`**: 
  - `User(AbstractUser)` with roles (`Patient`, `Doctor`, `Admin`)
  - `PatientProfile` (OneToOne → User)
  - `DoctorProfile` (OneToOne → User)
- **`clinics/`**: 
  - `Clinic`, `Specialty`
  - `DoctorClinic` (Many-to-Many junction)
  - `DoctorSpecialty` (Many-to-Many junction)
- **`appointments/`**: 
  - `Availability` (doctor availability slots)
  - `Appointment` (UNIQUE per availability slot)
  - `AppointmentAudit` (audit logging)

### Database Schema Features
- **Data Integrity**: Constraints, indexes, and validation rules as per PostgreSQL schema
- **Payment Tracking**: Fee tracking, billing status, and external references
- **Audit Trail**: Complete appointment audit logging
- **Role Consistency**: Database triggers ensure user role consistency

### Setup Commands (Completed)
```bash
# Install PostgreSQL dependencies
pip install -r requirements.txt

# Create database (PostgreSQL)
createdb clinic_management

# Generate migrations
python manage.py makemigrations accounts
python manage.py makemigrations clinics  
python manage.py makemigrations appointments

# Apply migrations
python manage.py migrate
```

### Data Export / Import (Fixtures)

Use Django fixtures to export/import data.

- Export only project apps (bash):
```bash
python manage.py dumpdata accounts clinics appointments \
  --natural-foreign --natural-primary --indent=2 > data_min.json
```

- Export everything except system tables (bash):
```bash
python manage.py dumpdata \
  --exclude=contenttypes \
  --exclude=auth.permission \
  --exclude=admin.logentry \
  --exclude=sessions \
  --natural-foreign --natural-primary \
  --indent=2 > backup_YYYYMMDD.json
```

- Import data (run after migrate):
```bash
python manage.py migrate
python manage.py loaddata backup_YYYYMMDD.json
# or per app fixtures
python manage.py loaddata accounts/fixtures/seed.json clinics/fixtures/seed.json appointments/fixtures/seed.json
```

- Windows PowerShell examples:
```powershell
# Export minimal apps data
python manage.py dumpdata accounts clinics appointments `
  --natural-foreign --natural-primary --indent 2 > .\fixtures_backup.json

# Reset data but keep schema
python manage.py flush --no-input

# Load seed data
python manage.py migrate
python manage.py loaddata .\accounts\fixtures\seed.json .\clinics\fixtures\seed.json .\appointments\fixtures\seed.json
```

Recommended fixture locations (auto-discovered by Django):
```
accounts/fixtures/seed.json
clinics/fixtures/seed.json
appointments/fixtures/seed.json
```

### Database Testing (Completed)
- **Connection Test**: `python manage.py check` - No issues found
- **Table Verification**: All 19 tables created successfully
- **Model Import Test**: Database connection and model imports working
- **Schema Validation**: Matches PostgreSQL schema from `create database.md`

#### Next Steps
- **APIs**  
  - In `accounts/views.py`: implement register, login, logout, activate, MFA (see `docs/api.md`).  
  - In `clinics/views.py` and `appointments/views.py`: fill in real data flows.


### C. Frontend & Modern Web — Suggested Next Steps

- **Templates (`templates/`)**  
  Example: `templates/dentists_list.html`

- **Static files (`static/`)**  
  - `static/css/app.css`  
  - `static/js/app.js`

- **AJAX**  
  Use `fetch('/api/...')` to render lists and handle form responses, following `docs/api.md`.

- **Modern frontend (optional)**  
  - Component bundler (Vite / Webpack)  
  - Or WebSocket for real-time updates (e.g. notifications, booking status)

---

### D. Testing, Docs & Project Management — Suggested Next Steps

- **Tests**  
  - Location: `accounts/tests/`, `clinics/tests/`, `appointments/tests/`  
  - Cover: views, models, core logic  
  - Run with:  
    ```bash
    python manage.py test -v 2
    ```

- **Docs**  
  - Keep `docs/api.md` updated when adding or changing endpoints.

- **Repository management**  
  - Use branches / PR / code reviews  
  - Keep `.gitignore` clean  
  - Keep `README` updated

---

### Local Run (Windows + VSCode)

- `config/settings/__init__.py` already defaults to `dev`, no environment variables needed.

**Install (PostgreSQL setup):**
```bash
# Install PostgreSQL
brew install postgresql@15
brew services start postgresql@15

# Install Python dependencies
pip install -r requirements.txt

# Create database
export PATH="/opt/homebrew/opt/postgresql@15/bin:$PATH"
createdb clinic_management
```
### Docs
- Keep `docs/api.md` up to date.
- Update it whenever endpoints are added or changed.

### Repository Management
- Use branches, pull requests, and code reviews.
- Keep `.gitignore` clean.
- Keep `README` updated.

### Local Run (Windows + VSCode)
- `config/settings/__init__.py` already defaults to `dev`; no environment variables needed.

#### Install (minimal)
- `pip install django`

#### Migrations (completed)
- `python manage.py makemigrations accounts` ✅
- `python manage.py makemigrations clinics` ✅
- `python manage.py makemigrations appointments` ✅
- `python manage.py migrate` ✅

#### Start server
- `python manage.py runserver`

#### Quick self-test
- http://127.0.0.1:8000/api/ping
- http://127.0.0.1:8000/api/dentists

---

### Quick Self-Test (new in this round)
- **CSRF flow fixed**: set `CSRF_COOKIE_HTTPONLY=False` (dev); cookie is readable by JS; no more 403.
- **Auth round-trip validated**: Register → Login → `/api/auth/me` → Logout works with unified JSON responses.
- **Conflict handling**: duplicate email returns `{ ok:false, error:{ code:'CONFLICT' } }`.
- **Role guards sanity check** (via temporary debug endpoints): expected 401 / 403 / 200 responses observed.
- **Paging helper sanity check**: `/dashboard/debug/users` returns `meta.page` and `page_size`, with bounded data length.


### Database Self-Test

Run a quick end-to-end DB check that creates sample users, clinic, specialty, availability, appointment, and an audit log, then prints a summary. Add `--cleanup` to remove test data after.

```bash
python manage.py db_selftest
python manage.py db_selftest --cleanup
```

Windows PowerShell:
```powershell
python manage.py db_selftest
python manage.py db_selftest --cleanup
```

## Frontend (React SPA)

- New `frontend/` directory contains a React 18 + MUI single-page app scaffolded per assignment guide.
- Uses axios with session-based auth and CSRF headers aligned to the Django backend JSON format.
- Key routes: patient and doctor dashboards via React Router + context-based auth guard.
- Install deps with `npm install` inside `frontend/`, start dev server via `npm start` (expects backend at `http://localhost:8000`).

### Setup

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

