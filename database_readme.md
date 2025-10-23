## Database setup (macOS and Windows)

This project uses PostgreSQL 15 and a database named `clinic_management` with schema `medical_appointment`.

### Phase 1 Refactoring (Completed)
The database has been refactored to improve the data model:
- ✅ **Removed** `admin` table (admins use `accounts_user` with `role='Admin'`)
- ✅ **Added** `doctor_clinics` junction table (doctors can work at multiple clinics)
- ✅ **Added** cancellation tracking to `appointments` (cancelled_at, cancelled_by_id, cancellation_reason, updated_at)
- ✅ **Removed** `clinics.doctor_id` column (replaced by many-to-many relationship)

### macOS (bash/zsh)

- Install PostgreSQL (Homebrew)
```bash
brew install postgresql@15
brew services start postgresql@15
psql --version
```

- Create/reset database
```bash
export PGPASSWORD=postgres
dropdb   -h localhost -p 5432 -U postgres clinic_management || true
psql -h localhost -p 5432 -U postgres -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='clinic_management' AND pid <> pg_backend_pid();" || true
dropdb   -h localhost -p 5432 -U postgres clinic_management || true
createdb -h localhost -p 5432 -U postgres clinic_management
```

- Initialize schema (creates and sets search_path to `medical_appointment`)
```bash
# From project root directory
psql -h localhost -p 5432 -U postgres -d clinic_management -f docs/db/init.sql
```

- Run Django migrations
```bash
source .venv/bin/activate  # or: . .venv/bin/activate
python manage.py migrate
```

- Populate sample data (recommended - includes clinics, doctors, patients, specialties)
```bash
python manage.py populate_sample_data
```

This will create:
- 3 clinics
- 5 specialties
- 1 admin user (admin@clinic.com / Admin123!@#)
- 3 doctors with profiles and specialty associations
- 5 patients with profiles
- 6 doctor-clinic relationships (Phase 1: Many-to-Many)

**Alternative: Manual Django data import/export**
```bash
# Export
python manage.py dumpdata accounts --indent 2      > docs/db/dumps/accounts.json
python manage.py dumpdata clinics  --indent 2      > docs/db/dumps/clinics.json
python manage.py dumpdata appointments --indent 2  > docs/db/dumps/appointments.json

# Import
python manage.py loaddata docs/db/dumps/accounts.json
python manage.py loaddata docs/db/dumps/clinics.json
python manage.py loaddata docs/db/dumps/appointments.json
```

### Windows (PowerShell)

- Install PostgreSQL
  - Download installer: `https://www.postgresql.org/download/windows/`
  - Or with Chocolatey (admin PowerShell):
```powershell
choco install postgresql15 -y
$env:Path += ";C:\Program Files\PostgreSQL\15\bin"
psql --version
```

- Create/reset database
```powershell
$env:PGPASSWORD = 'postgres'
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>$null
psql -h localhost -p 5432 -U postgres -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='clinic_management' AND pid <> pg_backend_pid();" 2>$null
dropdb   -h localhost -p 5432 -U postgres clinic_management 2>$null
createdb -h localhost -p 5432 -U postgres clinic_management
```

- Initialize schema
```powershell
# From project root directory
psql -h localhost -p 5432 -U postgres -d clinic_management -f "docs\db\init.sql"
```

- Run Django migrations
```powershell
.venv\Scripts\Activate.ps1  # Activate virtual environment
python manage.py migrate
```

- Populate sample data (recommended)
```powershell
python manage.py populate_sample_data
```

**Alternative: Manual Django data import/export**
```powershell
# Export
python manage.py dumpdata accounts --indent 2     > docs/db/dumps/accounts.json
python manage.py dumpdata clinics  --indent 2     > docs/db/dumps/clinics.json
python manage.py dumpdata appointments --indent 2 > docs/db/dumps/appointments.json

# Import
python manage.py loaddata docs/db/dumps/accounts.json
python manage.py loaddata docs/db/dumps/clinics.json
python manage.py loaddata docs/db/dumps/appointments.json
```

### Windows (CMD quick ref)

```cmd
set PGPASSWORD=postgres
dropdb -h localhost -p 5432 -U postgres clinic_management
psql -h localhost -p 5432 -U postgres -d postgres -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='clinic_management' AND pid <> pg_backend_pid();"
dropdb -h localhost -p 5432 -U postgres clinic_management
createdb -h localhost -p 5432 -U postgres clinic_management

psql -h localhost -p 5432 -U postgres -d clinic_management -f docs\db\init.sql

.venv\Scripts\activate.bat
python manage.py migrate
python manage.py populate_sample_data
```

---

## Database Structure (Phase 1)

### Core Tables in `medical_appointment` schema:

| Table | Purpose | Records (Sample) |
|-------|---------|------------------|
| **patient** | Patient records | 5 |
| **doctor** | Doctor records | 3 |
| **specialty** | Medical specialties | 5 |
| **clinics** | Clinic locations | 3 |
| **doctor_clinics** | Doctor-Clinic M:M junction ✨ | 6 |
| **doctor_specialties** | Doctor-Specialty M:M junction | 5 |
| **availabilities** | Doctor availability slots | 0 (empty) |
| **appointments** | Patient appointments | 0 (empty) |

### Managed by Django (default schema):

| Table | Purpose |
|-------|---------|
| **accounts_user** | Authentication (12 users: 4 admin, 3 doctor, 5 patient) |
| **accounts_doctorprofile** | Doctor profiles (3) |
| **accounts_patientprofile** | Patient profiles (5) |
| **accounts_mfasecret** | MFA/2FA secrets |
| **accounts_otpcode** | Email OTP codes |

### Key Features:

✅ **Many-to-Many Relationships:**
- Doctors ↔ Clinics (via `doctor_clinics`)
- Doctors ↔ Specialties (via `doctor_specialties`)

✅ **Cancellation Tracking:**
- `appointments.cancelled_at`
- `appointments.cancelled_by_id`
- `appointments.cancellation_reason`
- `appointments.updated_at` (auto-updated via trigger)

✅ **Triggers:**
- `trg_appointments_after_insert` - Mark availability as booked
- `trg_appointments_after_delete` - Mark availability as available
- `trg_appointments_updated` - Auto-update updated_at timestamp

---

## Notes:

- If `dropdb/createdb/psql` are not found, add PostgreSQL `bin` directory to your PATH.
- The schema file sets `search_path` to `medical_appointment`; Django dev settings also enforce this at connection time.
- **Admin users** do NOT use `medical_appointment.admin` table (removed in Phase 1). Admins are stored in `accounts_user` with `role='Admin'` and `is_staff=true`.
- **Sample login credentials:**
  - Admin: `admin@clinic.com` / `Admin123!@#`
  - Doctor: `dr.smith@clinic.com` / `Doctor123!@#`
  - Patient: `john.doe@example.com` / `Patient123!@#`