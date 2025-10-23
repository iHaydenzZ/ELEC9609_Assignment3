--
-- PostgreSQL database dump
--

\restrict SsPWTwmWC2DDa7r5s4xRzR4oghgcpBGruLy1r0VtdgosUz5WtR08JeqVxJbyQZu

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
-- Data for Name: specialty; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.specialty (id, name, description, fee) FROM stdin;
\.


--
-- Data for Name: doctor; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.doctor (id, name, email, phone, password_hash, gender, role, specialty_id, experience) FROM stdin;
\.


--
-- Data for Name: admin; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.admin (id, name, email, password_hash, role, doctor_id) FROM stdin;
\.


--
-- Data for Name: clinics; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.clinics (clinic_id, name, address, phone, opening_hours, doctor_id) FROM stdin;
\.


--
-- Data for Name: availabilities; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.availabilities (availability_id, doctor_id, clinic_id, start_time, end_time, available, created_at) FROM stdin;
\.


--
-- Data for Name: patient; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.patient (id, name, date_of_birth, email, phone, password_hash, gender, role) FROM stdin;
\.


--
-- Data for Name: appointments; Type: TABLE DATA; Schema: medical_appointment; Owner: postgres
--

COPY medical_appointment.appointments (id, patient_id, availability_id, status, specialty_id, fee, currency, billing_status, paid_at, created_at) FROM stdin;
\.


--
-- Name: admin_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.admin_id_seq', 1, false);


--
-- Name: appointments_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.appointments_id_seq', 1, false);


--
-- Name: availabilities_availability_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.availabilities_availability_id_seq', 1, false);


--
-- Name: clinics_clinic_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.clinics_clinic_id_seq', 1, false);


--
-- Name: doctor_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.doctor_id_seq', 1, false);


--
-- Name: patient_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.patient_id_seq', 1, false);


--
-- Name: specialty_id_seq; Type: SEQUENCE SET; Schema: medical_appointment; Owner: postgres
--

SELECT pg_catalog.setval('medical_appointment.specialty_id_seq', 1, false);


--
-- PostgreSQL database dump complete
--

\unrestrict SsPWTwmWC2DDa7r5s4xRzR4oghgcpBGruLy1r0VtdgosUz5WtR08JeqVxJbyQZu

