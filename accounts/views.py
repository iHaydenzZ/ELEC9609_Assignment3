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
from django.conf import settings
from common.responses import ok, err
from common.exceptions import DomainError, E_VALIDATION, E_AUTH_REQUIRED, E_CONFLICT, E_FORBIDDEN, E_NOT_FOUND
from .forms import CustomUserCreationForm, CustomAuthenticationForm, MFAEnableForm, MFAVerifyForm, EmailOTPForm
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

def _serialize_doctor_profile(profile: DoctorProfile) -> dict:
    """Serialize doctor profile and related user fields for API responses."""
    user = profile.user
    return {
        "id": profile.id,
        "userId": user.id,
        "email": user.email,
        "firstName": user.first_name or "",
        "lastName": user.last_name or "",
        "fullName": user.get_full_name(),
        "title": profile.title or "",
        "licenseNo": profile.license_no or "",
        "bio": profile.bio or "",
        "yearsExperience": profile.years_experience,
        "isActive": profile.is_active,
    }

@ensure_csrf_cookie  # 给前端设置 csrftoken Cookie，方便后续 AJAX 带上 CSRF 头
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

    # 1) email 格式校验
    EmailValidator()(email)

    # 2) 唯一性校验（用户名我们直接用 email，简单清晰）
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

    # 3) 密码复杂度（使用你在 settings 里配置的 AUTH_PASSWORD_VALIDATORS）
    #    传入“候选用户”以启用相似度校验等
    cand = User(username=email, email=email, first_name=name, role=role)
    try:
        validate_password(password, user=cand)
    except DjangoValidationError as e:
        # e.messages 是一个字符串列表
        return err(E_VALIDATION, "; ".join(e.messages), status=400)

    # 4) 创建用户（默认角色 PATIENT；accounts.User 中 role 有默认值）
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
        # 双重防线：并发或其他唯一性导致的冲突
        raise DomainError(E_CONFLICT, "Email already registered", status=409)

    # 同步到自定义 schema（medical_appointment）：Patient / Doctor（使用原生 SQL 避免 identity 列插入问题）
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
        # 不中断主注册流程，仅记录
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

    # 我们把 username 直接等于 email
    user = authenticate(request, username=email, password=password)
    if not user:
        # 避免泄露具体是邮箱不存在还是密码错误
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
    doctors = (
        DoctorProfile.objects
        .select_related("user")
        .order_by("user__last_name", "user__first_name", "user__email")
    )
    data = [_serialize_doctor_profile(doc) for doc in doctors]
    return ok(data=data, meta={"count": len(data)})

@require_http_methods(["GET", "PATCH", "PUT"])
def admin_doctor_detail(request, doctor_id: int):
    _ensure_admin(request)
    try:
        doctor = (
            DoctorProfile.objects
            .select_related("user")
            .get(pk=doctor_id)
        )
    except DoctorProfile.DoesNotExist:
        raise DomainError(E_NOT_FOUND, "Doctor not found", status=404)

    if request.method == "GET":
        return ok(data=_serialize_doctor_profile(doctor))

    data = _json_body(request)
    if not isinstance(data, dict):
        raise DomainError(E_VALIDATION, "Invalid payload", status=400)

    def extract(payload, *keys):
        for key in keys:
            if key in payload:
                return True, payload[key]
        return False, None

    user = doctor.user
    user_dirty = False
    profile_dirty = False
    user_update_fields: set[str] = set()
    profile_update_fields: set[str] = set()

    found, raw_email = extract(data, "email")
    if found:
        email = (raw_email or "").strip().lower()
        if not email:
            raise DomainError(E_VALIDATION, "Email cannot be empty", status=400)
        if email != user.email:
            if User.objects.filter(email=email).exclude(pk=user.pk).exists():
                raise DomainError(E_CONFLICT, "Email already registered", status=409)
            if User.objects.filter(username=email).exclude(pk=user.pk).exists():
                raise DomainError(E_CONFLICT, "Username already taken", status=409)
            user.email = email
            user.username = email
            user_dirty = True
            user_update_fields.update({"email", "username"})

    found, raw_first = extract(data, "firstName", "first_name")
    if found:
        user.first_name = (raw_first or "").strip()
        user_dirty = True
        user_update_fields.add("first_name")

    found, raw_last = extract(data, "lastName", "last_name")
    if found:
        user.last_name = (raw_last or "").strip()
        user_dirty = True
        user_update_fields.add("last_name")

    found, raw_title = extract(data, "title")
    if found:
        if raw_title is None:
            doctor.title = None
        else:
            doctor.title = str(raw_title).strip()
        profile_dirty = True
        profile_update_fields.add("title")

    found, raw_license = extract(data, "licenseNo", "license_no")
    if found:
        if raw_license is None:
            doctor.license_no = None
        else:
            doctor.license_no = str(raw_license).strip()
        profile_dirty = True
        profile_update_fields.add("license_no")

    found, raw_bio = extract(data, "bio")
    if found:
        if raw_bio is None:
            doctor.bio = None
        else:
            doctor.bio = str(raw_bio).strip()
        profile_dirty = True
        profile_update_fields.add("bio")

    found, raw_years = extract(data, "yearsExperience", "years_experience")
    if found:
        if raw_years in (None, ""):
            doctor.years_experience = None
        else:
            try:
                years = int(raw_years)
            except (TypeError, ValueError):
                raise DomainError(E_VALIDATION, "years_experience must be a non-negative integer", status=400)
            if years < 0:
                raise DomainError(E_VALIDATION, "years_experience must be non-negative", status=400)
            doctor.years_experience = years
        profile_dirty = True
        profile_update_fields.add("years_experience")

    found, raw_active = extract(data, "isActive", "is_active")
    if found:
        if isinstance(raw_active, bool):
            is_active = raw_active
        elif raw_active is None or (isinstance(raw_active, str) and not raw_active.strip()):
            raise DomainError(E_VALIDATION, "is_active cannot be empty", status=400)
        else:
            is_active = str(raw_active).strip().lower() in {"1", "true", "yes", "y", "on"}
        doctor.is_active = is_active
        profile_dirty = True
        profile_update_fields.add("is_active")

    if not (user_dirty or profile_dirty):
        return ok(data=_serialize_doctor_profile(doctor))

    with transaction.atomic():
        if user_dirty:
            if user_update_fields:
                user.save(update_fields=list(user_update_fields))
            else:
                user.save()
        if profile_dirty:
            if profile_update_fields:
                doctor.save(update_fields=list(profile_update_fields))
            else:
                doctor.save()
    doctor = (
        DoctorProfile.objects
        .select_related("user")
        .get(pk=doctor.pk)
    )
    return ok(data=_serialize_doctor_profile(doctor))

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
