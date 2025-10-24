# accounts/views.py
import json
import logging
from django.utils import timezone
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import get_user_model, authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import EmailValidator
from django.contrib.auth.password_validation import validate_password
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.db import IntegrityError
from django.db import connection
from django.db.utils import OperationalError, ProgrammingError
from django.conf import settings
from common.responses import ok, err
from common.exceptions import DomainError, E_VALIDATION, E_AUTH_REQUIRED, E_CONFLICT, E_FORBIDDEN, E_NOT_FOUND
from .forms import CustomUserCreationForm, CustomAuthenticationForm, MFAEnableForm, MFAVerifyForm, EmailOTPForm
from .models import MFASecret, OTPCode, DoctorMA
from clinics.models import SpecialtyMA
from .models import MFASecret, OTPCode, DoctorProfile, PatientMA, DoctorMA


logger = logging.getLogger(__name__)
User = get_user_model()

def _json_body(request):
    """Parse JSON body safely; return dict or raise."""
    try:
        if not request.body:
            return {}
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        raise DomainError(E_VALIDATION, "Invalid JSON", status=400)

def _require_fields(data: dict, fields: list[str]):
    """Ensure required fields exist and are non-empty."""
    missing = [f for f in fields if not data.get(f)]
    if missing:
        raise DomainError(E_VALIDATION, f"Missing fields: {', '.join(missing)}", status=400)

def _ensure_admin(request):
    """Ensure the requester is an authenticated admin user."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    if getattr(user, "role", None) != User.Roles.ADMIN:
        raise DomainError(E_FORBIDDEN, "Admin access required", status=403)
    return user

def _serialize_doctor_profile(doctor: DoctorMA) -> dict:
    """Serialize unmanaged DoctorMA records into API-friendly payloads."""
    specialty = getattr(doctor, "specialty", None)
    return {
        "id": doctor.id,
        "name": doctor.name,
        "email": doctor.email,
        "phone": doctor.phone,
        "gender": doctor.gender,
        "role": doctor.role,
        # "experience": doctor.experience,
        "specialty": {
            "id": getattr(specialty, "id", None),
            "name": getattr(specialty, "name", None),
            "description": getattr(specialty, "description", None),
            "fee": getattr(specialty, "fee", None),
        } if specialty else None,
    }

def _serialize_patient_profile(patient: PatientMA) -> dict:
    """Serialize unmanaged PatientMA records into API-friendly payloads."""
    return {
        "id": patient.id,
        "name": patient.name,
        "email": patient.email,
        "phone": patient.phone,
        "gender": getattr(patient, "gender", None),
        "dateOfBirth": getattr(patient, "date_of_birth", None),
        "role": getattr(patient, "role", None),
    }

@ensure_csrf_cookie  # set CSRF cookie on GET
@require_GET
def ping(request):
    return ok({"service": "dental", "version": "0.1"})

@csrf_exempt
@require_POST
def register(request):
    data = _json_body(request)
    _require_fields(data, ["name", "email", "password"])

    name = data["name"].strip()
    email = data["email"].strip().lower()
    password = data["password"]
    raw_role = data.get("role")
    role = (raw_role or User.Roles.PATIENT).strip()
    allowed_roles = {choice[0] for choice in User.Roles.choices}
    if role not in allowed_roles:
        role = User.Roles.PATIENT

    # 1) email format validation
    EmailValidator()(email)

    # 2) uniqueness validation (we use email as username, simple and clear)
    username_exists = User.objects.filter(username=email).exists()
    email_exists = User.objects.filter(email=email).exists()
    total_users = User.objects.count()
    logger.info(
        "register debug email=%s username_exists=%s email_exists=%s total_users=%s db=%s",
        email,
        username_exists,
        email_exists,
        total_users,
        settings.DATABASES.get("default"),
    )
    if username_exists or email_exists:
        raise DomainError(E_CONFLICT, "Email already registered", status=409)

    # 3) password complexity (use AUTH_PASSWORD_VALIDATORS configured in settings)
    #    Pass in "candidate user" to enable similarity checks, etc.
    cand = User(username=email, email=email, first_name=name, role=role)
    try:
        validate_password(password, user=cand)
    except DjangoValidationError as e:
        # e.messages is a list of strings
        return err(E_VALIDATION, "; ".join(e.messages), status=400)

    # 4) create user
    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=name,
                role=role,
            )
    except IntegrityError:
        # double-check uniqueness
        raise DomainError(E_CONFLICT, "Email already registered", status=409)

    #  schema（medical_appointment）：Patient / Doctor
    try:
        display_name = user.first_name or (user.email.split("@")[0] if user.email else "")
        if getattr(user, "role", User.Roles.PATIENT) == User.Roles.PATIENT:
            with connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO medical_appointment.patient (name, email, phone, password_hash, role)
                    VALUES (%s, %s, %s, %s, 'Patient'::medical_appointment.user_role)
                    ON CONFLICT (email) DO NOTHING
                    """,
                    [display_name, user.email, "", user.password],
                )
        elif getattr(user, "role", None) == User.Roles.DOCTOR:
            with connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO medical_appointment.doctor (name, email, phone, password_hash, role)
                    VALUES (%s, %s, %s, %s, 'Doctor'::medical_appointment.user_role)
                    ON CONFLICT (email) DO NOTHING
                    """,
                    [display_name, user.email, "", user.password],
                )
    except Exception as e:
        # dont block user creation on legacy sync failure
        logger.warning("register legacy sync failed email=%s err=%s", user.email, e)

    logger.info("New user registered: %s", user.username)
    return ok({"id": user.id, "username": user.username, "email": user.email, "role": user.role}, status=201)

@csrf_exempt
@require_POST
def login(request):
    data = _json_body(request)
    _require_fields(data, ["email", "password"])

    email = data["email"].strip().lower()
    password = data["password"]

    # We set username directly to email
    user = authenticate(request, username=email, password=password)
    if not user:
        # Avoid leaking whether email doesn't exist or password is incorrect
        return err(E_VALIDATION, "Invalid credentials", status=400)

    # If MFA enabled, require MFA verification first
    try:
        mfa_secret = user.mfa_secret
        if getattr(mfa_secret, 'is_enabled', False):
            # Stage login and redirect to MFA verify
            request.session['pending_user_id'] = user.id
            return ok({"mfaRequired": True, "redirect": "/accounts/mfa/verify/"})
    except Exception:
        pass

    auth_login(request, user)
    request.session.setdefault("_first_login_ts", timezone.now().timestamp())
    logger.info("User logged in: %s", user.username)
    return ok({"id": user.id, "username": user.username, "email": user.email, "role": user.role})

@require_POST
def logout(request):
    if not request.user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    auth_logout(request)
    return ok({"message": "Logged out"})

@require_GET
def me(request):
    if not request.user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)
    u = request.user
    return ok({"id": u.id, "username": u.username, "email": u.email, "role": getattr(u, "role", None)})

@require_GET
def admin_doctor_list(request):
    _ensure_admin(request)
    try:
        doctors = list(
            DoctorMA.objects
            .select_related("specialty")
            .order_by("name", "email")
        )
    except (ProgrammingError, OperationalError) as exc:
        message = str(exc)
        pgcode = getattr(exc, "pgcode", None)
        if (
            pgcode == "42P01"
            or ("does not exist" in message)
            or ("relation" in message)
        ):
            logger.warning("Legacy doctor table missing, returning empty list: %s", message)
            return ok(
                data=[],
                meta={
                    "count": 0,
                    "warning": "Legacy medical_appointment.* tables not found; doctor list is empty.",
                },
            )
        raise
    data = [_serialize_doctor_profile(doc) for doc in doctors]
    return ok(data=data, meta={"count": len(data)})

@require_GET
def admin_patient_list(request):
    _ensure_admin(request)
    try:
        patients = list(
            PatientMA.objects.order_by("name", "email")
        )
    except (ProgrammingError, OperationalError) as exc:
        message = str(exc)
        pgcode = getattr(exc, "pgcode", None)
        if (
            pgcode == "42P01"
            or ("does not exist" in message)
            or ("relation" in message)
        ):
            logger.warning("Legacy patient table missing, returning empty list: %s", message)
            return ok(
                data=[],
                meta={
                    "count": 0,
                    "warning": "Legacy medical_appointment.* tables not found; patient list is empty.",
                },
            )
        raise
    data = [_serialize_patient_profile(p) for p in patients]
    return ok(data=data, meta={"count": len(data)})

@require_http_methods(["GET", "PATCH", "PUT"])
def admin_doctor_detail(request, doctor_id: int):
    _ensure_admin(request)
    try:
        doctor = (
            DoctorMA.objects
            .select_related("specialty")
            .get(pk=doctor_id)
        )
    except DoctorMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Doctor not found", status=404)
    except (ProgrammingError, OperationalError) as exc:
        message = str(exc)
        pgcode = getattr(exc, "pgcode", None)
        if (
            pgcode == "42P01"
            or ("does not exist" in message)
            or ("relation" in message)
        ):
            logger.warning("Legacy doctor table missing when fetching detail: %s", message)
            raise DomainError(
                E_NOT_FOUND,
                "Legacy medical_appointment.* tables not found; cannot fetch doctor detail.",
                status=503,
            )
        raise

    if request.method == "GET":
        return ok(data=_serialize_doctor_profile(doctor))

    data = _json_body(request)
    if not isinstance(data, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    updates: list[str] = []
    valid_roles = {value for value, _ in DoctorMA._meta.get_field("role").choices if value}
    valid_genders = {value for value, _ in DoctorMA._meta.get_field("gender").choices if value}

    if "name" in data:
        new_name = (data.get("name") or "").strip()
        if not new_name:
            raise DomainError(E_VALIDATION, "name cannot be empty", status=400)
        if new_name != doctor.name:
            doctor.name = new_name
            updates.append("name")

    if "email" in data:
        new_email = (data.get("email") or "").strip().lower()
        if not new_email:
            raise DomainError(E_VALIDATION, "email cannot be empty", status=400)
        if new_email != doctor.email:
            if DoctorMA.objects.filter(email__iexact=new_email).exclude(pk=doctor.pk).exists():
                raise DomainError(E_CONFLICT, "Email already registered", status=409)
            doctor.email = new_email
            updates.append("email")

    if "phone" in data:
        new_phone = (data.get("phone") or "").strip()
        if not new_phone:
            raise DomainError(E_VALIDATION, "phone cannot be empty", status=400)
        if new_phone != doctor.phone:
            doctor.phone = new_phone
            updates.append("phone")

    if "role" in data:
        new_role = (data.get("role") or "").strip()
        if new_role and new_role not in valid_roles:
            raise DomainError(E_VALIDATION, "Invalid role value", status=400)
        if new_role != (doctor.role or ""):
            doctor.role = new_role or None
            updates.append("role")

    if "gender" in data:
        new_gender = (data.get("gender") or "").strip()
        if new_gender and new_gender not in valid_genders:
            raise DomainError(E_VALIDATION, "Invalid gender value", status=400)
        if new_gender != (doctor.gender or ""):
            doctor.gender = new_gender or None
            updates.append("gender")

    specialty_payload = None
    if "specialtyId" in data or "specialty_id" in data:
        specialty_payload = data.get("specialtyId", data.get("specialty_id"))
    elif isinstance(data.get("specialty"), dict):
        specialty_payload = data["specialty"].get("id")

    if specialty_payload is not None:
        if specialty_payload in ("", None):
            if doctor.specialty_id is not None:
                doctor.specialty = None
                updates.append("specialty")
        else:
            try:
                specialty_id = int(specialty_payload)
            except (TypeError, ValueError):
                raise DomainError(E_VALIDATION, "specialtyId must be an integer", status=400)
            try:
                specialty = SpecialtyMA.objects.get(pk=specialty_id)
            except SpecialtyMA.DoesNotExist:
                raise DomainError(E_NOT_FOUND, "Specialty not found", status=404)
            if doctor.specialty_id != specialty.id:
                doctor.specialty = specialty
                updates.append("specialty")

    if not updates:
        return ok(data=_serialize_doctor_profile(doctor))

    with transaction.atomic():
        doctor.save(update_fields=updates)

    doctor.refresh_from_db()
    return ok(data=_serialize_doctor_profile(doctor))
@csrf_exempt
@require_http_methods(["GET", "PATCH"])
def doctor_me(request):
    """
    GET  /api/doctors/me   -> read own profile
    PATCH /api/doctors/me  -> partial update {name, phone, specialtyId}
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        raise DomainError(E_AUTH_REQUIRED, "Login required", status=401)

    if getattr(user, "role", None) != User.Roles.DOCTOR:
        raise DomainError(E_FORBIDDEN, "Doctor access required", status=403)

    try:
        doc = DoctorMA.objects.get(email=user.email)
    except DoctorMA.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Doctor record not found", status=404)

    if request.method == "GET":
        return ok({
            "id": doc.id,
            "name": doc.name,
            "email": doc.email,
            "gender": getattr(doc, "gender", None),
            "specialtyId": getattr(doc, "specialty_id", None),
            "phone": getattr(doc, "phone", None),
        })

    # PATCH
    data = _json_body(request)
    if not isinstance(data, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    updates = {}

    # name / phone
    if "name" in data:
        v = data.get("name")
        if v is None or not str(v).strip():
            raise DomainError(E_VALIDATION, "name cannot be empty", status=400)
        updates["name"] = v
    if "phone" in data:
        updates["phone"] = data.get("phone")

    # specialtyId
    if "specialtyId" in data or "specialty_id" in data:
        raw_sid = data.get("specialtyId", data.get("specialty_id"))
        if raw_sid in (None, ""):
            # clear
            if getattr(doc, "specialty_id", None) is not None:
                doc.specialty = None
        else:
            try:
                sid = int(raw_sid)
            except (TypeError, ValueError):
                raise DomainError(E_VALIDATION, "specialtyId must be an integer", status=400)
            try:
                spec = SpecialtyMA.objects.get(pk=sid)
            except SpecialtyMA.DoesNotExist:
                raise DomainError(E_NOT_FOUND, "Specialty not found", status=404)
            if doc.specialty_id != spec.id:
                doc.specialty = spec

    # apply updates
    if "name" in updates:
        doc.name = updates["name"]
    if "phone" in updates:
        doc.phone = updates["phone"]

    with transaction.atomic():
        doc.save()

    return ok({
        "id": doc.id,
        "name": doc.name,
        "email": doc.email,
        "gender": getattr(doc, "gender", None),
        "specialtyId": getattr(doc, "specialty_id", None),
        "phone": getattr(doc, "phone", None),
    })



# Template-based views for web interface
def register_view(request):
    """Template-based registration view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Account created successfully for {user.email}')
            auth_login(request, user)
            return redirect('dashboard:index')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    """Template-based login view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            # If MFA enabled, redirect to MFA verify
            try:
                mfa_secret = user.mfa_secret
                if getattr(mfa_secret, 'is_enabled', False):
                    request.session['pending_user_id'] = user.id
                    messages.info(request, 'Please complete MFA verification.')
                    return redirect('accounts:mfa_verify')
            except Exception:
                pass

            auth_login(request, user)
            request.session.setdefault("_first_login_ts", timezone.now().timestamp())
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('dashboard:index')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    """Template-based logout view"""
    auth_logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('accounts:login')

@login_required
def profile_view(request):
    """User profile view"""
    return render(request, 'accounts/profile.html', {'user': request.user})

# MFA Views
@login_required
def mfa_setup(request):
    """Setup MFA for user"""
    try:
        mfa_secret = request.user.mfa_secret
    except MFASecret.DoesNotExist:
        mfa_secret = MFASecret.objects.create(user=request.user)
        mfa_secret.generate_secret()
        mfa_secret.save()
    
    if request.method == 'POST':
        form = MFAEnableForm(request.user, request.POST)
        if form.is_valid():
            mfa_secret.is_enabled = True
            mfa_secret.save()
            messages.success(request, 'MFA has been enabled successfully!')
            return redirect('accounts:profile')
    else:
        form = MFAEnableForm(request.user)
    
    return render(request, 'accounts/mfa_setup.html', {
        'form': form,
        'mfa_secret': mfa_secret,
        'qr_code_url': mfa_secret.get_qr_code_url()
    })

@login_required
def mfa_disable(request):
    """Disable MFA for user"""
    if request.method == 'POST':
        try:
            mfa_secret = request.user.mfa_secret
            mfa_secret.delete()
            messages.success(request, 'MFA has been disabled successfully!')
        except MFASecret.DoesNotExist:
            messages.info(request, 'MFA was not enabled.')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/mfa_disable.html')

def mfa_verify(request):
    """MFA verification during login"""
    # Template flow: allow staged user id for MFA
    if not request.user.is_authenticated:
        pending_id = request.session.get('pending_user_id')
        if not pending_id:
            return redirect('accounts:login')
        try:
            staged_user = User.objects.get(id=pending_id)
        except User.DoesNotExist:
            return redirect('accounts:login')
        user_for_form = staged_user
    else:
        user_for_form = request.user
    
    # Check if user has MFA enabled
    try:
        mfa_secret = user_for_form.mfa_secret
        if not getattr(mfa_secret, 'is_enabled', False):
            return redirect('dashboard:index')
    except (MFASecret.DoesNotExist, AttributeError):
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = MFAVerifyForm(user_for_form, request.POST)
        if form.is_valid():
            # On success, finalize login if staged
            if not request.user.is_authenticated:
                auth_login(request, user_for_form)
            try:
                mfa_secret = user_for_form.mfa_secret
                mfa_secret.last_used = timezone.now()
                mfa_secret.save()
            except Exception:
                pass
            request.session.pop('pending_user_id', None)
            request.session.setdefault("_first_login_ts", timezone.now().timestamp())
            messages.success(request, 'MFA verification successful!')
            return redirect('dashboard:index')
    else:
        form = MFAVerifyForm(user_for_form)
    
    return render(request, 'accounts/mfa_verify.html', {'form': form})

def send_email_otp(request):
    """Send OTP via email (placeholder - would need email backend)"""
    if request.method == 'POST':
        user_email = request.POST.get('email')
        try:
            user = User.objects.get(email=user_email)
            # Create OTP code
            otp = OTPCode.objects.create(user=user)
            
            # In a real implementation, you would send email here
            # For now, we'll just log it
            logger.info(f"OTP for {user.email}: {otp.code}")
            
            messages.info(request, f'OTP sent to {user.email}. Code: {otp.code} (for testing)')
            return redirect('accounts:verify_email_otp', user_id=user.id)
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
    
    return render(request, 'accounts/send_email_otp.html')

def verify_email_otp(request, user_id):
    """Verify email OTP"""
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('accounts:login')
    
    if request.method == 'POST':
        form = EmailOTPForm(user, request.POST)
        if form.is_valid():
            auth_login(request, user)
            request.session.setdefault("_first_login_ts", timezone.now().timestamp())
            messages.success(request, 'Login successful!')
            return redirect('dashboard:index')
    else:
        form = EmailOTPForm(user)
    
    return render(request, 'accounts/verify_email_otp.html', {'form': form, 'user': user})



@require_GET
def admin_user_list(request):
    """
    GET /api/admin/users
    List all users (only Admin)
    """
    _ensure_admin(request)

    users = User.objects.all().order_by("id")
    data = [{
        "id": u.id,
        "email": u.email,
        "role": u.role,
        "is_staff": u.is_staff,
        "is_active": u.is_active,
        "username": u.username,  # only for admin use
    } for u in users]
    return ok(data=data, meta={"count": len(data)})


@require_http_methods(["GET", "PATCH"])
def admin_user_detail(request, user_id: int):
    _ensure_admin(request)

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "User not found", status=404)

    if request.method == "GET":
        return ok({
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_staff": user.is_staff,
            "is_active": user.is_active,
            "username": user.username,
        })

    data = _json_body(request)
    if not isinstance(data, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    old_email = user.email
    old_role = user.role

    updates = []
    email_changed = False
    role_changed = False

    if "email" in data:
        new_email = (data.get("email") or "").strip().lower()
        if not new_email:
            raise DomainError(E_VALIDATION, "email cannot be empty", status=400)
        if new_email != user.email:
            if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
                raise DomainError(E_CONFLICT, "Email already registered", status=409)
            user.email = new_email
            user.username = new_email
            updates += ["email", "username"]
            email_changed = True

    if "role" in data:
        new_role = data.get("role")
        valid_roles = {choice[0] for choice in User.Roles.choices}
        if new_role not in valid_roles:
            raise DomainError(E_VALIDATION, "Invalid role value", status=400)
        if new_role != user.role:
            user.role = new_role
            updates.append("role")
            role_changed = True

    if "is_staff" in data:
        new_is_staff = bool(data.get("is_staff"))
        if new_is_staff != user.is_staff:
            user.is_staff = new_is_staff
            updates.append("is_staff")

    if "is_active" in data:
        new_is_active = bool(data.get("is_active"))
        if new_is_active != user.is_active:
            user.is_active = new_is_active
            updates.append("is_active")

    if not updates:
        return ok({
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_staff": user.is_staff,
            "is_active": user.is_active,
            "username": user.username,
        })

    from django.db import transaction
    with transaction.atomic():
        user.save(update_fields=updates)

        # —— Legacy （best-effort）——
        try:
            with connection.cursor() as cur:
                cur.execute('SET search_path TO medical_appointment;')

                # A) if email changed: sync email field in legacy tables
                if email_changed:
                    for tbl in ("doctor", "patient", "admin"):
                        cur.execute(
                            f'UPDATE {tbl} SET email = %s WHERE email = %s',
                            [user.email, old_email]
                        )

                # B) if role changed: sync role field in legacy tables
                if role_changed:
                    role_val = user.role  # "Doctor"/"Patient"/"Admin"
                    # only one table should match, but we update all for consistency
                    for tbl in ("doctor", "patient", "admin"):
                        cur.execute(
                            f"UPDATE {tbl} SET role = %s WHERE email = %s",
                            [role_val, user.email]
                        )

                    # extra if needed: if switching to Doctor, ensure doctor record exists
                    if user.role == User.Roles.DOCTOR:
                        cur.execute("SELECT 1 FROM doctor WHERE email = %s LIMIT 1", [user.email])
                        if cur.fetchone() is None:
                            # name: pick first_name or email prefix
                            display_name = user.first_name or (user.email.split("@")[0] if user.email else "")
                            cur.execute(
                                """
                                INSERT INTO doctor (name, email, phone, password_hash, role)
                                VALUES (%s, %s, %s, %s, 'Doctor'::medical_appointment.user_role)
                                """,
                                [display_name, user.email, "", user.password]
                            )
                    # if switching away from Doctor, we do NOT delete the legacy record
        except Exception:
            # if legacy sync fails, dont block user update
            pass

    return ok({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_staff": user.is_staff,
        "is_active": user.is_active,
        "username": user.username,
    })

