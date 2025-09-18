-- ============================================================================
--  PostgreSQL schema — Updated ERD (Plan A; all keys are INT)
--  Focus: data consistency, optionality, delete behaviors, payment rules
-- ============================================================================

BEGIN;

-- Extensions
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ========== Users ============================================================
CREATE TABLE IF NOT EXISTS users (
  user_id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email         CITEXT NOT NULL,
  password_hash TEXT   NOT NULL,
  role          TEXT   NOT NULL CHECK (role IN ('Patient','Doctor','Admin')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_users_email UNIQUE (email)
);

-- ========== Patient Profiles (soft-delete; protected by RESTRICT) ===========
CREATE TABLE IF NOT EXISTS patient_profiles (
  patient_profile_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id            INT NOT NULL
                      REFERENCES users(user_id) ON DELETE RESTRICT,
  full_name          TEXT NOT NULL,
  dob                DATE,
  gender             TEXT,
  phone              TEXT,
  insurance_id       TEXT,
  is_active          BOOLEAN NOT NULL DEFAULT TRUE,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_patient_profiles_user UNIQUE (user_id),
  CONSTRAINT chk_patient_name_nonblank CHECK (btrim(full_name) <> '')
);

-- Enforce role consistency: patient_profiles requires Users.role = Patient
CREATE OR REPLACE FUNCTION assert_user_role_patient() RETURNS trigger AS $$
DECLARE r TEXT;
BEGIN
  SELECT role INTO r FROM users WHERE user_id = NEW.user_id;
  IF r <> 'Patient' THEN
    RAISE EXCEPTION 'Patient profile requires user role = Patient';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_patient_role ON patient_profiles;
CREATE TRIGGER trg_patient_role
BEFORE INSERT OR UPDATE ON patient_profiles
FOR EACH ROW EXECUTE FUNCTION assert_user_role_patient();

-- ========== Doctor Profiles (soft-delete; protected by RESTRICT) ============
CREATE TABLE IF NOT EXISTS doctor_profiles (
  doctor_profile_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id           INT NOT NULL
                    REFERENCES users(user_id) ON DELETE RESTRICT,
  license_no        TEXT,
  title             TEXT,
  bio               TEXT,
  years_experience  INT CHECK (years_experience IS NULL OR years_experience >= 0),
  is_active         BOOLEAN NOT NULL DEFAULT TRUE,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_doctor_profiles_user UNIQUE (user_id)
);

-- Enforce role consistency: doctor_profiles requires Users.role = Doctor
CREATE OR REPLACE FUNCTION assert_user_role_doctor() RETURNS trigger AS $$
DECLARE r TEXT;
BEGIN
  SELECT role INTO r FROM users WHERE user_id = NEW.user_id;
  IF r <> 'Doctor' THEN
    RAISE EXCEPTION 'Doctor profile requires user role = Doctor';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_doctor_role ON doctor_profiles;
CREATE TRIGGER trg_doctor_role
BEFORE INSERT OR UPDATE ON doctor_profiles
FOR EACH ROW EXECUTE FUNCTION assert_user_role_doctor();

-- ========== Clinics (CI-unique name; nonblank) ==============================
CREATE TABLE IF NOT EXISTS clinics (
  clinic_id     INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          TEXT NOT NULL,
  address       TEXT,
  phone         TEXT,
  opening_hours TEXT,
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_clinic_name_nonblank CHECK (btrim(name) <> '')
);
-- Case-insensitive uniqueness on name
CREATE UNIQUE INDEX IF NOT EXISTS uq_clinics_name_ci ON clinics (LOWER(name));

-- ========== Specialties (CI-unique name; nonblank) ==========================
CREATE TABLE IF NOT EXISTS specialties (
  specialty_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          TEXT NOT NULL,
  description   TEXT,
  CONSTRAINT chk_specialty_name_nonblank CHECK (btrim(name) <> '')
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_specialties_name_ci ON specialties (LOWER(name));

-- ========== Junctions: Doctor_Clinic & Doctor_Specialty =====================
CREATE TABLE IF NOT EXISTS doctor_clinic (
  doctor_clinic_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  doctor_id        INT NOT NULL
                   REFERENCES doctor_profiles(doctor_profile_id) ON DELETE CASCADE,
  clinic_id        INT NOT NULL
                   REFERENCES clinics(clinic_id) ON DELETE CASCADE,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_doctor_clinic UNIQUE (doctor_id, clinic_id)
);

CREATE TABLE IF NOT EXISTS doctor_specialty (
  doctor_specialty_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  doctor_id           INT NOT NULL
                      REFERENCES doctor_profiles(doctor_profile_id) ON DELETE CASCADE,
  specialty_id        INT NOT NULL
                      REFERENCES specialties(specialty_id) ON DELETE CASCADE,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_doctor_specialty UNIQUE (doctor_id, specialty_id)
);

-- ========== Availabilities (capacity=1; non-overlap per doctor) =============
CREATE TABLE IF NOT EXISTS availabilities (
  availability_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  doctor_id       INT NOT NULL
                  REFERENCES doctor_profiles(doctor_profile_id) ON DELETE RESTRICT,
  clinic_id       INT NOT NULL
                  REFERENCES clinics(clinic_id) ON DELETE RESTRICT,
  start_time      TIMESTAMPTZ NOT NULL,
  end_time        TIMESTAMPTZ NOT NULL,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_availability_time_order CHECK (end_time > start_time),
  CONSTRAINT chk_availability_min_len CHECK (end_time >= start_time + INTERVAL '5 minutes')
);

-- Prevent overlapping active slots for the same doctor using half-open range [start, end)
ALTER TABLE availabilities
  ADD CONSTRAINT ex_avail_no_overlap_per_doctor
  EXCLUDE USING gist (
    doctor_id WITH =,
    tstzrange(start_time, end_time, '[)') WITH &&
  )
  WHERE (is_active);

-- Helpful indexes for schedule queries
CREATE INDEX IF NOT EXISTS idx_avail_doctor_start ON availabilities(doctor_id, start_time);
CREATE INDEX IF NOT EXISTS idx_avail_clinic_start ON availabilities(clinic_id, start_time);

-- ========== Appointments (derive doctor/clinic via availability) ============
CREATE TABLE IF NOT EXISTS appointments (
  appointment_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  patient_id      INT NOT NULL
                  REFERENCES patient_profiles(patient_profile_id) ON DELETE RESTRICT,
  availability_id INT NOT NULL
                  REFERENCES availabilities(availability_id) ON DELETE RESTRICT,
  status          TEXT NOT NULL DEFAULT 'scheduled'
                  CHECK (status IN ('scheduled','completed','canceled','no_show')),
  -- Payment snapshot (Plan A)
  fee_cents       INT  NOT NULL DEFAULT 0 CHECK (fee_cents >= 0),
  currency        TEXT NOT NULL DEFAULT 'AUD' CHECK (currency ~ '^[A-Z]{3}$'),
  billing_status  TEXT NOT NULL DEFAULT 'unpaid' CHECK (billing_status IN ('unpaid','paid')),
  paid_at         TIMESTAMPTZ,
  external_ref    TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  -- One appointment per availability slot (prevents double booking)
  CONSTRAINT uq_appointments_availability UNIQUE (availability_id),
  -- If paid, require an external reference
  CONSTRAINT chk_paid_external_ref CHECK (
    (billing_status = 'paid' AND external_ref IS NOT NULL)
    OR (billing_status = 'unpaid')
  )
);

-- Maintain paid_at coherence with billing_status
CREATE OR REPLACE FUNCTION enforce_paid_at() RETURNS trigger AS $$
BEGIN
  IF NEW.billing_status = 'paid' AND NEW.paid_at IS NULL THEN
    NEW.paid_at := NOW();
  ELSIF NEW.billing_status = 'unpaid' AND NEW.paid_at IS NOT NULL THEN
    NEW.paid_at := NULL;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_enforce_paid_at ON appointments;
CREATE TRIGGER trg_enforce_paid_at
BEFORE INSERT OR UPDATE OF billing_status, paid_at ON appointments
FOR EACH ROW EXECUTE FUNCTION enforce_paid_at();

-- Helpful indexes for common lookups
CREATE INDEX IF NOT EXISTS idx_appt_patient       ON appointments(patient_id);
CREATE INDEX IF NOT EXISTS idx_appt_availability  ON appointments(availability_id);
CREATE INDEX IF NOT EXISTS idx_appt_created       ON appointments(created_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS uq_appt_external_ref
  ON appointments(external_ref) WHERE external_ref IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_appt_patient_unpaid
  ON appointments(patient_id, created_at DESC)
  WHERE billing_status = 'unpaid';

COMMENT ON TABLE appointments IS
  'Doctor and clinic are derived via availability; one appointment per slot.';

-- ========== Appointment Audit (cascade on parent delete) =====================
CREATE TABLE IF NOT EXISTS appointment_audit (
  audit_id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  appointment_id INT NOT NULL
                 REFERENCES appointments(appointment_id) ON DELETE CASCADE,
  actor_user_id  INT NOT NULL
                 REFERENCES users(user_id) ON DELETE CASCADE,
  action         TEXT  NOT NULL,     -- e.g., create, update_status, mark_paid
  old_values     JSONB,
  new_values     JSONB,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Audit query helpers
CREATE INDEX IF NOT EXISTS idx_appt_audit_appt_time  ON appointment_audit(appointment_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_appt_audit_actor_time ON appointment_audit(actor_user_id, created_at DESC);

-- ========== Optional: Row-Level Security (enable when app sets app.user_id) ==
-- ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY p_patient_see_own
-- ON appointments
-- FOR SELECT USING (
--   EXISTS (
--     SELECT 1 FROM patient_profiles pp
--     WHERE pp.patient_profile_id = appointments.patient_id
--       AND pp.user_id = current_setting('app.user_id')::INT
--   )
-- );

COMMIT;