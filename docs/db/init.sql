-- ================================
-- Schema: medical_appointment
-- ================================
CREATE SCHEMA IF NOT EXISTS medical_appointment;
SET search_path = medical_appointment, public;

-- ----------------
-- 1) Enum types
-- ----------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'gender') THEN
        CREATE TYPE gender AS ENUM ('Male', 'Female');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
        CREATE TYPE user_role AS ENUM ('Doctor', 'Patient', 'Admin');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'appointment_status') THEN
        CREATE TYPE appointment_status AS ENUM ('Waiting', 'Finished');
    END IF;
END$$;

-- ----------------
-- 2) Core tables
-- ----------------

-- patient
CREATE TABLE IF NOT EXISTS patient (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(30)        NOT NULL,
    date_of_birth   DATE,
    email           VARCHAR(300)       NOT NULL UNIQUE,
    phone           VARCHAR(30)        NOT NULL,
    password_hash   VARCHAR(300)       NOT NULL,
    gender          gender,
    role            user_role
);

-- specialty
CREATE TABLE IF NOT EXISTS specialty (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(30)        NOT NULL,
    description     VARCHAR(300)       NOT NULL,
    fee             DOUBLE PRECISION   NOT NULL CHECK (fee >= 0)
);

-- doctor
CREATE TABLE IF NOT EXISTS doctor (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(30)        NOT NULL,
    email           VARCHAR(300)       NOT NULL UNIQUE,
    phone           VARCHAR(30)        NOT NULL,
    password_hash   VARCHAR(300)       NOT NULL,
    gender          gender,
    role            user_role,
    specialty_id    INT REFERENCES specialty(id) ON UPDATE CASCADE ON DELETE SET NULL,
    experience      VARCHAR(300)
);

-- admin
-- 注：ERD里 admin 既有 role，也画了与 doctor 的“has”关系并出现了 doctor_id 字段。
-- 这里先按单列外键实现（一个 admin 关联一个 doctor）。若你要多对多，请改用联结表。
CREATE TABLE IF NOT EXISTS admin (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(30)        NOT NULL,
    email           VARCHAR(300)       NOT NULL UNIQUE,
    password_hash   VARCHAR(300)       NOT NULL,
    role            user_role,
    doctor_id       INT REFERENCES doctor(id) ON UPDATE CASCADE ON DELETE SET NULL
);

-- clinics
-- ERD 显示 clinic → doctor 为“has”，且 clinics 表含 doctor_id NOT NULL
CREATE TABLE IF NOT EXISTS clinics (
    clinic_id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name            VARCHAR(300)       NOT NULL,
    address         VARCHAR(300),
    phone           VARCHAR(30),
    opening_hours   VARCHAR(300),
    doctor_id       INT NOT NULL REFERENCES doctor(id) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- availabilities（医生在某诊所的可预约时段）
CREATE TABLE IF NOT EXISTS availabilities (
    availability_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doctor_id       INT NOT NULL REFERENCES doctor(id)   ON UPDATE CASCADE ON DELETE CASCADE,
    clinic_id       INT NOT NULL REFERENCES clinics(clinic_id) ON UPDATE CASCADE ON DELETE CASCADE,
    start_time      TIMESTAMPTZ       NOT NULL,
    end_time        TIMESTAMPTZ       NOT NULL,
    available       BOOLEAN           NOT NULL,
    created_at      TIMESTAMPTZ       NOT NULL DEFAULT now(),
    CHECK (end_time > start_time)
);

-- appointments（预约）
-- ERD: 需要 patient_id、availability_id、status、specialty_id、fee、currency、billing_status、paid_at、created_at
-- 业务上常希望一个 availability 只能被预约一次，因此加 UNIQUE(availability_id)
CREATE TABLE IF NOT EXISTS appointments (
    id              INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    patient_id      INT  NOT NULL REFERENCES patient(id) ON UPDATE CASCADE ON DELETE CASCADE,
    availability_id INT  NOT NULL REFERENCES availabilities(availability_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    status          appointment_status,
    specialty_id    INT  REFERENCES specialty(id) ON UPDATE CASCADE ON DELETE SET NULL,
    fee             DOUBLE PRECISION   NOT NULL CHECK (fee >= 0),
    currency        VARCHAR(300)       NOT NULL,
    billing_status  VARCHAR(300)       NOT NULL,
    paid_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ       NOT NULL DEFAULT now(),
    UNIQUE (availability_id)
);

-- ----------------
-- 3) Helpful indexes
-- ----------------
CREATE INDEX IF NOT EXISTS idx_patient_phone        ON patient(phone);
CREATE INDEX IF NOT EXISTS idx_doctor_phone         ON doctor(phone);
CREATE INDEX IF NOT EXISTS idx_avail_doctor_time    ON availabilities(doctor_id, start_time);
CREATE INDEX IF NOT EXISTS idx_avail_clinic_time    ON availabilities(clinic_id, start_time);
CREATE INDEX IF NOT EXISTS idx_appt_patient_created ON appointments(patient_id, created_at);
CREATE INDEX IF NOT EXISTS idx_appt_status          ON appointments(status);

-- ----------------
-- 4) Optional: 触发器例子（保持 availabilities.available 与预约占用的一致性）
--    当产生预约时，将对应时段标为不可用；当删除预约时恢复可用。
-- ----------------
CREATE OR REPLACE FUNCTION mark_availability_booked()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE availabilities SET available = FALSE WHERE availability_id = NEW.availability_id;
  RETURN NEW;
END$$;

CREATE OR REPLACE FUNCTION mark_availability_released()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE availabilities SET available = TRUE WHERE availability_id = OLD.availability_id;
  RETURN OLD;
END$$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_trigger WHERE tgname = 'trg_appointments_after_insert'
  ) THEN
    CREATE TRIGGER trg_appointments_after_insert
    AFTER INSERT ON appointments
    FOR EACH ROW EXECUTE FUNCTION mark_availability_booked();
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_trigger WHERE tgname = 'trg_appointments_after_delete'
  ) THEN
    CREATE TRIGGER trg_appointments_after_delete
    AFTER DELETE ON appointments
    FOR EACH ROW EXECUTE FUNCTION mark_availability_released();
  END IF;
END$$;
