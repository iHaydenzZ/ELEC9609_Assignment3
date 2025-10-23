--
-- PostgreSQL database dump
--

\restrict piG2IEQjRjbEvAnWbjZIF4047dV914ewXqFWu5UZVSqVQdYzNWK0m8fxX4sjRnh

-- Dumped from database version 15.14 (Homebrew)
-- Dumped by pg_dump version 15.14 (Homebrew)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: medical_appointment; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA medical_appointment;


ALTER SCHEMA medical_appointment OWNER TO postgres;

--
-- Name: appointment_status; Type: TYPE; Schema: medical_appointment; Owner: postgres
--

CREATE TYPE medical_appointment.appointment_status AS ENUM (
    'Waiting',
    'Finished'
);


ALTER TYPE medical_appointment.appointment_status OWNER TO postgres;

--
-- Name: gender; Type: TYPE; Schema: medical_appointment; Owner: postgres
--

CREATE TYPE medical_appointment.gender AS ENUM (
    'Male',
    'Female'
);


ALTER TYPE medical_appointment.gender OWNER TO postgres;

--
-- Name: user_role; Type: TYPE; Schema: medical_appointment; Owner: postgres
--

CREATE TYPE medical_appointment.user_role AS ENUM (
    'Doctor',
    'Patient',
    'Admin'
);


ALTER TYPE medical_appointment.user_role OWNER TO postgres;

--
-- Name: mark_availability_booked(); Type: FUNCTION; Schema: medical_appointment; Owner: postgres
--

CREATE FUNCTION medical_appointment.mark_availability_booked() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  UPDATE availabilities SET available = FALSE WHERE availability_id = NEW.availability_id;
  RETURN NEW;
END$$;


ALTER FUNCTION medical_appointment.mark_availability_booked() OWNER TO postgres;

--
-- Name: mark_availability_released(); Type: FUNCTION; Schema: medical_appointment; Owner: postgres
--

CREATE FUNCTION medical_appointment.mark_availability_released() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  UPDATE availabilities SET available = TRUE WHERE availability_id = OLD.availability_id;
  RETURN OLD;
END$$;


ALTER FUNCTION medical_appointment.mark_availability_released() OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: admin; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.admin (
    id integer NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(300) NOT NULL,
    password_hash character varying(300) NOT NULL,
    role medical_appointment.user_role,
    doctor_id integer
);


ALTER TABLE medical_appointment.admin OWNER TO postgres;

--
-- Name: admin_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.admin ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.admin_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: appointments; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.appointments (
    id integer NOT NULL,
    patient_id integer NOT NULL,
    availability_id integer NOT NULL,
    status medical_appointment.appointment_status,
    specialty_id integer,
    fee double precision NOT NULL,
    currency character varying(300) NOT NULL,
    billing_status character varying(300) NOT NULL,
    paid_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT appointments_fee_check CHECK ((fee >= (0)::double precision))
);


ALTER TABLE medical_appointment.appointments OWNER TO postgres;

--
-- Name: appointments_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.appointments ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.appointments_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: availabilities; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.availabilities (
    availability_id integer NOT NULL,
    doctor_id integer NOT NULL,
    clinic_id integer NOT NULL,
    start_time timestamp with time zone NOT NULL,
    end_time timestamp with time zone NOT NULL,
    available boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT availabilities_check CHECK ((end_time > start_time))
);


ALTER TABLE medical_appointment.availabilities OWNER TO postgres;

--
-- Name: availabilities_availability_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.availabilities ALTER COLUMN availability_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.availabilities_availability_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: clinics; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.clinics (
    clinic_id integer NOT NULL,
    name character varying(300) NOT NULL,
    address character varying(300),
    phone character varying(30),
    opening_hours character varying(300),
    doctor_id integer NOT NULL
);


ALTER TABLE medical_appointment.clinics OWNER TO postgres;

--
-- Name: clinics_clinic_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.clinics ALTER COLUMN clinic_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.clinics_clinic_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: doctor; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.doctor (
    id integer NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(300) NOT NULL,
    phone character varying(30) NOT NULL,
    password_hash character varying(300) NOT NULL,
    gender medical_appointment.gender,
    role medical_appointment.user_role,
    specialty_id integer,
    experience character varying(300)
);


ALTER TABLE medical_appointment.doctor OWNER TO postgres;

--
-- Name: doctor_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.doctor ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.doctor_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: patient; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.patient (
    id integer NOT NULL,
    name character varying(30) NOT NULL,
    date_of_birth date,
    email character varying(300) NOT NULL,
    phone character varying(30) NOT NULL,
    password_hash character varying(300) NOT NULL,
    gender medical_appointment.gender,
    role medical_appointment.user_role
);


ALTER TABLE medical_appointment.patient OWNER TO postgres;

--
-- Name: patient_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.patient ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.patient_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: specialty; Type: TABLE; Schema: medical_appointment; Owner: postgres
--

CREATE TABLE medical_appointment.specialty (
    id integer NOT NULL,
    name character varying(30) NOT NULL,
    description character varying(300) NOT NULL,
    fee double precision NOT NULL,
    CONSTRAINT specialty_fee_check CHECK ((fee >= (0)::double precision))
);


ALTER TABLE medical_appointment.specialty OWNER TO postgres;

--
-- Name: specialty_id_seq; Type: SEQUENCE; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE medical_appointment.specialty ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME medical_appointment.specialty_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: admin admin_email_key; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.admin
    ADD CONSTRAINT admin_email_key UNIQUE (email);


--
-- Name: admin admin_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.admin
    ADD CONSTRAINT admin_pkey PRIMARY KEY (id);


--
-- Name: appointments appointments_availability_id_key; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.appointments
    ADD CONSTRAINT appointments_availability_id_key UNIQUE (availability_id);


--
-- Name: appointments appointments_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.appointments
    ADD CONSTRAINT appointments_pkey PRIMARY KEY (id);


--
-- Name: availabilities availabilities_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.availabilities
    ADD CONSTRAINT availabilities_pkey PRIMARY KEY (availability_id);


--
-- Name: clinics clinics_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.clinics
    ADD CONSTRAINT clinics_pkey PRIMARY KEY (clinic_id);


--
-- Name: doctor doctor_email_key; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.doctor
    ADD CONSTRAINT doctor_email_key UNIQUE (email);


--
-- Name: doctor doctor_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.doctor
    ADD CONSTRAINT doctor_pkey PRIMARY KEY (id);


--
-- Name: patient patient_email_key; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.patient
    ADD CONSTRAINT patient_email_key UNIQUE (email);


--
-- Name: patient patient_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.patient
    ADD CONSTRAINT patient_pkey PRIMARY KEY (id);


--
-- Name: specialty specialty_pkey; Type: CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.specialty
    ADD CONSTRAINT specialty_pkey PRIMARY KEY (id);


--
-- Name: idx_appt_patient_created; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_appt_patient_created ON medical_appointment.appointments USING btree (patient_id, created_at);


--
-- Name: idx_appt_status; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_appt_status ON medical_appointment.appointments USING btree (status);


--
-- Name: idx_avail_clinic_time; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_avail_clinic_time ON medical_appointment.availabilities USING btree (clinic_id, start_time);


--
-- Name: idx_avail_doctor_time; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_avail_doctor_time ON medical_appointment.availabilities USING btree (doctor_id, start_time);


--
-- Name: idx_doctor_phone; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_doctor_phone ON medical_appointment.doctor USING btree (phone);


--
-- Name: idx_patient_phone; Type: INDEX; Schema: medical_appointment; Owner: postgres
--

CREATE INDEX idx_patient_phone ON medical_appointment.patient USING btree (phone);


--
-- Name: appointments trg_appointments_after_delete; Type: TRIGGER; Schema: medical_appointment; Owner: postgres
--

CREATE TRIGGER trg_appointments_after_delete AFTER DELETE ON medical_appointment.appointments FOR EACH ROW EXECUTE FUNCTION medical_appointment.mark_availability_released();


--
-- Name: appointments trg_appointments_after_insert; Type: TRIGGER; Schema: medical_appointment; Owner: postgres
--

CREATE TRIGGER trg_appointments_after_insert AFTER INSERT ON medical_appointment.appointments FOR EACH ROW EXECUTE FUNCTION medical_appointment.mark_availability_booked();


--
-- Name: admin admin_doctor_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.admin
    ADD CONSTRAINT admin_doctor_id_fkey FOREIGN KEY (doctor_id) REFERENCES medical_appointment.doctor(id) ON UPDATE CASCADE ON DELETE SET NULL;


--
-- Name: appointments appointments_availability_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.appointments
    ADD CONSTRAINT appointments_availability_id_fkey FOREIGN KEY (availability_id) REFERENCES medical_appointment.availabilities(availability_id) ON UPDATE CASCADE ON DELETE RESTRICT;


--
-- Name: appointments appointments_patient_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.appointments
    ADD CONSTRAINT appointments_patient_id_fkey FOREIGN KEY (patient_id) REFERENCES medical_appointment.patient(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: appointments appointments_specialty_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.appointments
    ADD CONSTRAINT appointments_specialty_id_fkey FOREIGN KEY (specialty_id) REFERENCES medical_appointment.specialty(id) ON UPDATE CASCADE ON DELETE SET NULL;


--
-- Name: availabilities availabilities_clinic_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.availabilities
    ADD CONSTRAINT availabilities_clinic_id_fkey FOREIGN KEY (clinic_id) REFERENCES medical_appointment.clinics(clinic_id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: availabilities availabilities_doctor_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.availabilities
    ADD CONSTRAINT availabilities_doctor_id_fkey FOREIGN KEY (doctor_id) REFERENCES medical_appointment.doctor(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: clinics clinics_doctor_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.clinics
    ADD CONSTRAINT clinics_doctor_id_fkey FOREIGN KEY (doctor_id) REFERENCES medical_appointment.doctor(id) ON UPDATE CASCADE ON DELETE RESTRICT;


--
-- Name: doctor doctor_specialty_id_fkey; Type: FK CONSTRAINT; Schema: medical_appointment; Owner: postgres
--

ALTER TABLE ONLY medical_appointment.doctor
    ADD CONSTRAINT doctor_specialty_id_fkey FOREIGN KEY (specialty_id) REFERENCES medical_appointment.specialty(id) ON UPDATE CASCADE ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

\unrestrict piG2IEQjRjbEvAnWbjZIF4047dV914ewXqFWu5UZVSqVQdYzNWK0m8fxX4sjRnh

