## Database setup (macOS and Windows)

This project uses PostgreSQL 15 and a database named `clinic_management` with schema `medical_appointment`.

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
psql -h localhost -p 5432 -U postgres -d clinic_management -f /Users/alastor/Downloads/25S2/ELEC9609/Project/Thu-13-16-06/docs/db/init.sql
```

- Django data import/export
```bash
cd /Users/alastor/Downloads/25S2/ELEC9609/Project/Thu-13-16-06

# Export
python3 manage.py dumpdata accounts --indent 2      > docs/db/dumps/accounts.json
python3 manage.py dumpdata clinics  --indent 2      > docs/db/dumps/clinics.json
python3 manage.py dumpdata appointments --indent 2  > docs/db/dumps/appointments.json

# Import
python3 manage.py migrate
python3 manage.py loaddata docs/db/dumps/accounts.json
python3 manage.py loaddata docs/db/dumps/clinics.json
python3 manage.py loaddata docs/db/dumps/appointments.json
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
psql -h localhost -p 5432 -U postgres -d clinic_management -f "C:\\Users\\alastor\\Downloads\\25S2\\ELEC9609\\Project\\Thu-13-16-06\\docs\\db\\init.sql"
```

- Django data import/export
```powershell
cd "C:\\Users\\alastor\\Downloads\\25S2\\ELEC9609\\Project\\Thu-13-16-06"

# Export
python manage.py dumpdata accounts --indent 2     > docs/db/dumps/accounts.json
python manage.py dumpdata clinics  --indent 2     > docs/db/dumps/clinics.json
python manage.py dumpdata appointments --indent 2 > docs/db/dumps/appointments.json

# Import
python manage.py migrate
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

psql -h localhost -p 5432 -U postgres -d clinic_management -f C:\Users\alastor\Downloads\25S2\ELEC9609\Project\Thu-13-16-06\docs\db\init.sql

cd C:\Users\alastor\Downloads\25S2\ELEC9609\Project\Thu-13-16-06
python manage.py migrate
```

Notes:
- If `dropdb/createdb/psql` are not found, add PostgreSQL `bin` directory to your PATH.
- The schema file sets `search_path` to `medical_appointment`; Django dev settings also enforce this at connection time.