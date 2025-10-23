"""
Management command to populate sample data from sample_data.json
Usage: python manage.py populate_sample_data
"""
import json
import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction, connection
from accounts.models import DoctorProfile, PatientProfile

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate database with sample users from sample_data.json'


    def ensure_base_tables(self):
        # Always work inside our schema
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment, public;")

            # clinics: 主键名脚本里用的是 clinic_id，所以这里按 clinic_id 定义
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clinics (
                    clinic_id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    address TEXT,
                    phone TEXT,
                    opening_hours TEXT
                )
            """)

            # specialty: name 唯一，后面按 name 查 id
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS specialty (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    fee NUMERIC(10,2) DEFAULT 0
                )
            """)

            # doctor: email 唯一，用于 ON CONFLICT(email) UPSERT
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS doctor (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    phone TEXT,
                    password_hash TEXT,
                    specialty_id INTEGER REFERENCES specialty(id) ON DELETE SET NULL,
                    gender TEXT,
                    role TEXT
                )
            """)

            # patient: email 唯一
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patient (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    date_of_birth DATE,
                    email TEXT NOT NULL UNIQUE,
                    phone TEXT,
                    password_hash TEXT,
                    gender TEXT,
                    role TEXT
                )
            """)

    # ------------- 修正：关联表，放到类级别；引用正确外键表名 -------------
    def ensure_doctor_specialty_table(self):
        if getattr(self, "_doctor_specialty_checked", False):
            return
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment, public;")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS doctor_specialties (
                    id SERIAL PRIMARY KEY,
                    doctor_id INTEGER NOT NULL
                        REFERENCES doctor(id) ON DELETE CASCADE,
                    specialty_id INTEGER NOT NULL
                        REFERENCES specialty(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                doctor_specialties_doctor_specialty_idx
                ON doctor_specialties (doctor_id, specialty_id)
            """)
        self._doctor_specialty_checked = True

    def ensure_doctor_clinic_table(self):
        """Phase 1: Ensure doctor_clinics junction table exists"""
        if getattr(self, "_doctor_clinic_checked", False):
            return
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment, public;")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS doctor_clinics (
                    id SERIAL PRIMARY KEY,
                    doctor_id INTEGER NOT NULL
                        REFERENCES doctor(id) ON DELETE CASCADE,
                    clinic_id INTEGER NOT NULL
                        REFERENCES clinics(clinic_id) ON DELETE CASCADE,
                    is_primary BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
            """)
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                doctor_clinics_doctor_clinic_idx
                ON doctor_clinics (doctor_id, clinic_id)
            """)
        self._doctor_clinic_checked = True

    def handle(self, *args, **options):
        # Get path to sample_data.json
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        json_path = os.path.join(base_dir, 'sample_data.json')

        if not os.path.exists(json_path):
            self.stdout.write(self.style.ERROR(f'sample_data.json not found at {json_path}'))
            return

        # Load JSON data
        with open(json_path, 'r') as f:
            data = json.load(f)

        # Ensure base tables exist first (clinics/specialty/doctor/patient)
        self.ensure_base_tables()

        # Ensure join tables exist
        self.ensure_doctor_specialty_table()
        self.ensure_doctor_clinic_table()  # Phase 1: doctor-clinic M2M

        with transaction.atomic():
            # Create clinics first
            clinics_data = data.get('clinics', [])
            for clinic_data in clinics_data:
                self.create_clinic(clinic_data)

            # Create specialties with fees
            specialties_data = data.get('specialties', [])
            specialty_fees = {
                "General Dentistry": 150.00,
                "Orthodontics": 300.00,
                "Pediatric Dentistry": 180.00,
                "Cosmetic Dentistry": 400.00,
                "Oral Surgery": 500.00
            }
            for specialty_data in specialties_data:
                fee = specialty_fees.get(specialty_data['name'], 200.00)
                self.create_specialty(specialty_data, fee)

            # Create admin account (if not exists)
            admin_data = data.get('admin')
            if admin_data:
                self.create_admin(admin_data)

            # Create doctors
            doctors = data.get('doctors', [])
            for doctor_data in doctors:
                self.create_doctor(doctor_data)

            # Create patients
            patients = data.get('patients', [])
            for patient_data in patients:
                self.create_patient(patient_data)

        self.stdout.write(self.style.SUCCESS('\n' + '='*60))
        self.stdout.write(self.style.SUCCESS('Successfully populated sample data!'))
        self.stdout.write(self.style.SUCCESS('='*60))
        self.stdout.write(self.style.SUCCESS(f'Clinics: {len(clinics_data)}'))
        self.stdout.write(self.style.SUCCESS(f'Specialties: {len(specialties_data)}'))
        self.stdout.write(self.style.SUCCESS(f'Admin: 1'))
        self.stdout.write(self.style.SUCCESS(f'Doctors: {len(doctors)}'))
        self.stdout.write(self.style.SUCCESS(f'Patients: {len(patients)}'))

    


    def create_admin(self, admin_data):
        """Create or update admin account"""
        email = admin_data['email']

        # Check if admin exists
        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f'  Admin {email} already exists, skipping'))
            return

        user = User.objects.create_user(
            username=email,
            email=email,
            password=admin_data['password'],
            first_name=admin_data.get('name', 'Admin'),
            role='Admin',
            is_staff=True,
            is_superuser=True
        )
        self.stdout.write(self.style.SUCCESS(f'  ✓ Created admin: {email}'))

    def create_clinic(self, clinic_data):
        """Create clinic using raw SQL"""
        name = clinic_data['name']

        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Check if exists
            cursor.execute("SELECT clinic_id FROM clinics WHERE name = %s", [name])
            if cursor.fetchone():
                self.stdout.write(self.style.WARNING(f'  Clinic {name} already exists, skipping'))
                return

            # Insert
            cursor.execute("""
                INSERT INTO clinics (name, address, phone, opening_hours)
                VALUES (%s, %s, %s, %s)
            """, [
                name,
                clinic_data.get('address'),
                clinic_data.get('phone'),
                clinic_data.get('opening_hours')
            ])

        self.stdout.write(self.style.SUCCESS(f'  ✓ Created clinic: {name}'))

    def create_specialty(self, specialty_data, fee):
        """Create specialty using raw SQL"""
        name = specialty_data['name']

        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Check if exists
            cursor.execute("SELECT id FROM specialty WHERE name = %s", [name])
            if cursor.fetchone():
                self.stdout.write(self.style.WARNING(f'  Specialty {name} already exists, skipping'))
                return

            # Insert
            cursor.execute("""
                INSERT INTO specialty (name, description, fee)
                VALUES (%s, %s, %s)
            """, [
                name,
                specialty_data.get('description'),
                fee
            ])

        self.stdout.write(self.style.SUCCESS(f'  ✓ Created specialty: {name} (${fee})'))

    def create_doctor(self, doctor_data):
        """Create doctor and profile"""
        email = doctor_data['email']

        # Create or update user record
        name_parts = doctor_data['name'].split(' ', 1)
        first = name_parts[0] if name_parts else ''
        last = name_parts[1] if len(name_parts) > 1 else ''

        user = User.objects.filter(email=email).first()
        created_user = False
        if user:
            updated = False
            if user.username != email:
                user.username = email
                updated = True
            if user.first_name != first:
                user.first_name = first
                updated = True
            if user.last_name != last:
                user.last_name = last
                updated = True
            if getattr(user, "role", None) != User.Roles.DOCTOR:
                user.role = User.Roles.DOCTOR
                updated = True
            if updated:
                user.save(update_fields=["username", "first_name", "last_name", "role"])
        else:
            user = User.objects.create_user(
                username=email,
                email=email,
                password=doctor_data['password'],
                first_name=first,
                last_name=last,
                role=User.Roles.DOCTOR,
            )
            created_user = True

        # Create doctor profile
        profile_data = doctor_data.get('profile', {})
        DoctorProfile.objects.update_or_create(
            user=user,
            defaults={
                "license_no": profile_data.get('license_no'),
                "title": profile_data.get('title'),
                "years_experience": profile_data.get('years_experience')
            }
        )

        # Also create doctor record in medical_appointment schema
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Get specialty_id for the first specialty (if exists)
            specialty_id = None
            specialties = doctor_data.get('specialties', [])
            if specialties and len(specialties) > 0:
                cursor.execute("SELECT id FROM specialty WHERE name = %s LIMIT 1", [specialties[0]])
                result = cursor.fetchone()
                if result:
                    specialty_id = result[0]

            # Insert doctor into medical_appointment.doctor table
            # Gender must be 'Male' or 'Female', otherwise NULL
            gender = profile_data.get('gender')
            if gender not in ('Male', 'Female'):
                gender = None

            cursor.execute("""
                INSERT INTO doctor (name, email, phone, password_hash, specialty_id, gender, role)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (email) DO UPDATE SET
                    name = EXCLUDED.name,
                    specialty_id = EXCLUDED.specialty_id
            """, [
                doctor_data['name'],
                email,
                profile_data.get('phone', ''),
                user.password,  # Already hashed
                specialty_id,
                gender,
                'Doctor'
            ])

            cursor.execute("SELECT id FROM doctor WHERE email = %s LIMIT 1", [email])
            doctor_row = cursor.fetchone()
            if not doctor_row:
                raise RuntimeError('Doctor record not found in medical_appointment schema')
            doctor_id = doctor_row[0]

            desired_specialty_ids = []
            for specialty_name in specialties:
                cursor.execute("SELECT id FROM specialty WHERE name = %s LIMIT 1", [specialty_name])
                spec_row = cursor.fetchone()
                if spec_row:
                    desired_specialty_ids.append(spec_row[0])

            if desired_specialty_ids:
                placeholders = ','.join(['%s'] * len(desired_specialty_ids))
                cursor.execute(
                    f"DELETE FROM doctor_specialties WHERE doctor_id = %s AND specialty_id NOT IN ({placeholders})",
                    [doctor_id, *desired_specialty_ids]
                )
            else:
                cursor.execute("DELETE FROM doctor_specialties WHERE doctor_id = %s", [doctor_id])

            for spec_id in desired_specialty_ids:
                cursor.execute("""
                    INSERT INTO doctor_specialties (doctor_id, specialty_id)
                    VALUES (%s, %s)
                    ON CONFLICT (doctor_id, specialty_id) DO NOTHING
                """, [doctor_id, spec_id])

            # Phase 1: Associate doctor with clinics (Many-to-Many)
            clinic_names = doctor_data.get('clinics', [])
            if clinic_names:
                for idx, clinic_name in enumerate(clinic_names):
                    cursor.execute("SELECT clinic_id FROM clinics WHERE name = %s LIMIT 1", [clinic_name])
                    clinic_row = cursor.fetchone()
                    if clinic_row:
                        clinic_id = clinic_row[0]
                        is_primary = (idx == 0)  # First clinic is primary
                        cursor.execute("""
                            INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (doctor_id, clinic_id) DO UPDATE SET is_primary = EXCLUDED.is_primary
                        """, [doctor_id, clinic_id, is_primary])

        status_label = 'Created' if created_user else 'Updated'
        self.stdout.write(self.style.SUCCESS(f'  ✓ {status_label} doctor: {doctor_data["name"]} ({email})'))

    def create_patient(self, patient_data):
        """Create patient and profile"""
        email = patient_data['email']

        # Check if patient exists
        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f'  Patient {email} already exists, skipping'))
            return

        # Create user
        name_parts = patient_data['name'].split(' ', 1)
        user = User.objects.create_user(
            username=email,
            email=email,
            password=patient_data['password'],
            first_name=name_parts[0] if name_parts else '',
            last_name=name_parts[1] if len(name_parts) > 1 else '',
            role='Patient'
        )

        # Create patient profile
        profile_data = patient_data.get('profile', {})
        PatientProfile.objects.create(
            user=user,
            full_name=patient_data['name'],
            dob=profile_data.get('dob'),
            gender=profile_data.get('gender'),
            phone=profile_data.get('phone'),
            insurance_id=profile_data.get('insurance_id')
        )

        # Also create patient record in medical_appointment schema
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO medical_appointment;")

            # Insert patient into medical_appointment.patient table
            # Gender must be 'Male' or 'Female', otherwise NULL
            gender = profile_data.get('gender')
            if gender not in ('Male', 'Female'):
                gender = None

            cursor.execute("""
                INSERT INTO patient (name, date_of_birth, email, phone, password_hash, gender, role)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (email) DO UPDATE SET
                    name = EXCLUDED.name,
                    date_of_birth = EXCLUDED.date_of_birth,
                    phone = EXCLUDED.phone,
                    gender = EXCLUDED.gender
            """, [
                patient_data['name'],
                profile_data.get('dob'),
                email,
                profile_data.get('phone'),
                user.password,  # Already hashed
                gender,
                'Patient'
            ])

        self.stdout.write(self.style.SUCCESS(f'  ✓ Created patient: {patient_data["name"]} ({email})'))
