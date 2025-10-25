# Backend Startup Guide

This document covers everything needed to boot the Django backend for the Dental Appointment Scheduling System on macOS and Windows. The backend targets **Python 3.11+** and **PostgreSQL 15** with a database named `clinic_management` and the schema `medical_appointment` (enforced via `config/settings/dev.py`).

- Default settings: `config/settings/__init__.py` imports `dev`, so no extra `DJANGO_SETTINGS_MODULE` export is required for local work.
- Unified JSON responses: success `{ "ok": true, "data": {} }`, failure `{ "ok": false, "error": { "code", "message" } }`.
- Health check and auth sanity endpoints live under `/api` (see `docs/api.md` for the full contract).

---

## Quick Start (all platforms)

1. Ensure PostgreSQL is running locally and the `clinic_management` database + `medical_appointment` schema exist (`docs/db/init.sql` sets this up).
2. Create/activate a Python virtual environment.
3. `pip install -r requirements.txt`
4. `python manage.py migrate`
5. (Optional) `python manage.py populate_sample_data`
6. `python manage.py runserver`
7. Hit `http://127.0.0.1:8000/api/ping` to confirm the backend is serving requests.

---

## macOS (Terminal / zsh / bash)

> Replace `pip` with `pip3` if your system defaults to Python 2.x.

### 1. Install prerequisites

```bash
brew install postgresql@15
brew services start postgresql@15
python3 --version
pip3 --version
```

### 2. Create/reset the database

```bash
export PGPASSWORD=postgres
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>/dev/null || true
createdb -h localhost -p 5432 -U postgres clinic_management
psql -h localhost -p 5432 -U postgres -d clinic_management -f docs/db/init.sql
```

The SQL script ensures the `medical_appointment` schema exists and is set as the default search_path so that Django migrations target the correct schema.

### 3. Prepare the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run migrations and seed sample data

```bash
python manage.py migrate
python manage.py populate_sample_data   # optional but gives usable accounts & clinics
```

Sample logins (from `readme_database.md`):
- Admin `admin@clinic.com / Admin123!@#`
- Doctor `dr.smith@clinic.com / Doctor123!@#`
- Patient `john.doe@example.com / Patient123!@#`

### 5. Launch the development server

```bash
python manage.py runserver 0.0.0.0:8000
```

### 6. Smoke-test the API

```bash
curl http://127.0.0.1:8000/api/ping
curl http://127.0.0.1:8000/api/dentists
```

Both endpoints should return `{ "ok": true, ... }` payloads.

---

## Windows (PowerShell)

> Run PowerShell as a regular user unless you are installing system packages; admin rights are only required for Chocolatey or the PostgreSQL installer.

### 1. Install prerequisites

```powershell
# Option A: installer from postgresql.org
# Option B: Chocolatey (admin shell)
choco install postgresql15 -y
$env:Path += ";C:\Program Files\PostgreSQL\15\bin"

python --version   # or py --version
pip --version
```

### 2. Create/reset the database

```powershell
$env:PGPASSWORD = 'postgres'
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>$null
createdb -h localhost -p 5432 -U postgres clinic_management
psql -h localhost -p 5432 -U postgres -d clinic_management -f "docs\db\init.sql"
```

### 3. Prepare the Python environment

```powershell
py -3.11 -m venv .venv          # adjust version if needed
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run migrations and optional seed data

```powershell
python manage.py migrate
python manage.py populate_sample_data
```

### 5. Launch the development server

```powershell
python manage.py runserver
```

### 6. Smoke-test the API

```powershell
Invoke-WebRequest http://127.0.0.1:8000/api/ping | Select-Object -ExpandProperty Content
Invoke-WebRequest http://127.0.0.1:8000/api/dentists | Select-Object -ExpandProperty Content
```

---

## Environment Variables & Configuration

- Database overrides (optional): `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. Defaults match the commands above (`clinic_management / postgres / postgres / localhost / 5432`).
- `DATABASES["default"]["OPTIONS"]["options"] = "-c search_path=medical_appointment"` so your PostgreSQL role must be allowed to create/read objects in that schema.
- Tests: `DJANGO_SETTINGS_MODULE=config.settings.test` (see `config/settings/test.py`).
- Static files & templates are configured in `config/settings/base.py`; no manual steps required for local dev.

---

## Useful Django Commands

```bash
python manage.py createsuperuser       # add admin accounts
python manage.py db_selftest           # insert & verify representative DB records
python manage.py db_selftest --cleanup # remove the records created by the self-test
python manage.py shell_plus            # (if django-extensions installed) inspect data
python manage.py showmigrations        # confirm migration status
```

Windows users can run the same commands after activating `.venv\Scripts\Activate.ps1`.

---

## Troubleshooting

- **`psql: could not connect`** – ensure PostgreSQL service is running and that your PATH includes the PostgreSQL `bin` directory.
- **`django.db.utils.ProgrammingError: schema "medical_appointment" does not exist`** – rerun `docs/db/init.sql` against the `clinic_management` database.
- **`django.db.utils.OperationalError: FATAL: database "clinic_management" does not exist`** – run `createdb` (see platform-specific steps).
- **`ModuleNotFoundError`** – confirm the virtual environment is activated before running Django commands.
- **Port already in use** – supply another port: `python manage.py runserver 8001`.

For deeper database instructions (resets, sample data exports/imports, schema diagrams) see `readme_database.md`.

---

## Verification Checklist

- [ ] `python manage.py check` (Django system checks)
- [ ] `python manage.py migrate` completes with no pending migrations
- [ ] `python manage.py runserver` starts and logs `Starting development server at http://127.0.0.1:8000/`
- [ ] `http://127.0.0.1:8000/api/ping` returns `{ "ok": true }`
- [ ] Optional: `python manage.py test` (requires `config.settings.test`)

Once all boxes are ticked, the backend is ready for frontend integration or manual QA.
